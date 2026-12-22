"""Label-side comparison of the local applicability selector against Stage 3C D."""

import argparse
import json
from collections import defaultdict
from time import perf_counter

from app.knowledge.document_evidence import EvidencePackage
from app.knowledge.documentary_query import interpret_documentary_query
from app.knowledge.retrieval_catalogue import RankedVersion
from pilot import HERE, connect, evaluate, integrity
from reranking import document_order
from scope_selection import scoped
from scorecard import load
from selector_inputs import archive_spans, check_state, digest, order
from selector_score import hits, times


def measure(state, base, lookup, sections, case):
    name = case["id"]
    saved = state["pools"][name]
    if saved["exact_rows"]:
        return {**base, "decision": "unchanged_verified_rows", "added_ms": 0, "added_candidates": 0}
    meaning = interpret_documentary_query(case["query"])
    spans = [lookup[key] for key in order(state, name)]
    docs = document_order([RankedVersion(**d) for d in saved["documents"]], spans, meaning)
    start = perf_counter()
    documents, results, ranked, status = scoped(meaning, spans, docs, sections)
    ms = round((perf_counter() - start) * 1000, 2)
    pkg = EvidencePackage("available" if results else "no_match", documents, results)
    row = evaluate(case, lambda _: (pkg, {}, ranked))
    row.pop("client_cpu_ms")
    row.update(
        latency_ms=round(base["latency_ms"] + ms, 2),
        decision=status,
        added_ms=ms,
        before={
            "passage_rank": base["passage_rank"],
            "document_rank": base["document_rank"],
            "pool_rank": base["pool_rank"],
        },
        added_candidates=len({s.key for s in ranked} - {s.key for s in spans}),
    )
    return row


def metrics(rows):
    scores = [hits(r["document_rank"], r["passage_rank"]) for r in rows]
    return {
        **{k: sum(r[k] for r in scores) for k in scores[0]},
        "cases": len(rows),
        "pool": sum(bool(r["pool_rank"]) for r in rows),
        "privacy": sum(bool(r["privacy_failure"]) for r in rows),
        "source_conflicts": sum(bool(r["source_conflict"]) for r in rows),
    }


def replay(complete=False):
    state, base = check_state()
    fixture = load(HERE / "pilot-fixture.json")
    cases = fixture["cases"]
    saved = load(HERE / "selector-results.json")
    indices = [row["request"]["index"] for row in saved["rows"]]
    engine = connect()
    try:
        lookup = archive_spans(engine, state["identity"])
        snapshot = integrity(engine)
        if snapshot != saved["snapshot"]:
            raise ValueError("Database fingerprints changed")
    finally:
        engine.dispose()
    sections = defaultdict(list)
    for span in lookup.values():
        sections[span.source.version].append(span)
    if complete:
        cached = load(HERE / "scope-corrected.json")
        if (
            cached["code_sha256"] != digest((HERE / "scope_selection.py").read_bytes())
            or cached["checkpoint"] != state["identity"]
            or not all(cached["counts_met"].values())
            or [r["id"] for r in cached["rows"]] != [cases[i]["id"] for i in indices]
        ):
            raise ValueError("Unqualified or stale diagnostic")
        existing = dict(zip(indices, cached["rows"], strict=True))
        indices = list(range(len(cases)))
        rows = [
            existing[i] if i in existing else measure(state, base[i], lookup, sections, cases[i])
            for i in indices
        ]
    else:
        rows = [measure(state, base[i], lookup, sections, cases[i]) for i in indices]
    before = metrics([base[i] for i in indices])
    after = metrics(rows)
    paired = zip(rows, indices, strict=True)
    lost = [
        r["id"]
        for r, i in paired
        if 0 < base[i]["passage_rank"] <= 5 and not 0 < r["passage_rank"] <= 5
    ]
    gates = {k: after[k] - before[k] >= n for k, n in {"p5": 7, "doc5": 2, "package": 3}.items()}
    gates["controls"] = not lost
    gates["disclosure_and_explicit_scope"] = not after["privacy"] and not after["source_conflicts"]
    report = {
        "scope": f"Local only, {len(rows)} exposed cases. Each row includes D time plus measured selection. No hosted response, developer paraphrase or answer label used in selection.",
        "code_sha256": digest((HERE / "scope_selection.py").read_bytes()),
        "checkpoint": state["identity"],
        "baseline": before,
        "after": after,
        "counts_met": gates,
        "controls_lost": lost,
        "same_database_snapshot": True,
        "api_calls": 0,
        "added_ms": times([r["added_ms"] for r in rows]),
        "replay_ms": times([r["latency_ms"] for r in rows]),
        "rows": rows,
    }
    for k in ["form", "authority"]:
        report[k] = {
            g: metrics([r for r in rows if r[k] == g]) for g in sorted({r[k] for r in rows})
        }
    if complete:
        control = load(HERE / "results.json")["variants"]["A"]["by_form"]
        report["lost_vs_D"] = lost
        gates["controls"] = not any(r["id"] in lost for r in cached["rows"])
        gates.update(
            {
                k: after[k] >= n
                for k, n in {"doc30": 40, "doc5": 38, "pool": 40, "package": 40, "p5": 36}.items()
            }
        )
        report["major_form_regressions"] = [
            form
            for form, current in report["form"].items()
            if any(
                control[form][original]["5"] - current[key] >= 2
                for original, key in (("document", "doc5"), ("passage", "p5"))
            )
        ]
        gates["language"] = not report["major_form_regressions"]
        gates["normal_latency"] = report["replay_ms"]["p95"] <= 2000
    path = HERE / ("scope-pilot.json" if complete else "scope-corrected.json")
    with path.open("x", encoding="utf-8", newline="\n") as out:
        out.write(json.dumps(report, indent=2) + "\n")
    print(before, after, gates, lost, report["replay_ms"])
    for r in rows:
        print(
            r["id"],
            r["decision"],
            r["document_rank"],
            r["passage_rank"],
            r["pool_rank"],
            r["added_candidates"],
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--complete", action="store_true")
    replay(parser.parse_args().complete)

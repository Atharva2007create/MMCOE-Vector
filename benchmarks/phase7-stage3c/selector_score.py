"""Offline, label-side analysis. Never imports a client to request an evaluation."""

import json
from collections import Counter
from statistics import median, quantiles
from time import perf_counter

from app.chat.phase7_evaluate import fold
from app.knowledge.documentary_query import interpret_documentary_query
from app.knowledge.retrieval_catalogue import RankedVersion
from pilot import CHECKPOINTS, HERE, connect, integrity, supports
from reranking import document_order
from scorecard import load
from selection import select_passages
from selector_inputs import (
    INPUT,
    POOL_DIGEST,
    archive_spans,
    check_state,
    clean,
    digest,
    order,
    pack,
    pack_hash,
    records,
)
from selector_trial import LEDGER, MODEL, REVIEWED, approval, validate


def times(values):
    return {
        "median": round(median(values), 2),
        "p95": round(quantiles(values, n=20, method="inclusive")[-1], 2)
        if len(values) > 1
        else values[0],
    }


def read_ledger(path, entries, indices, reviewed):
    if approval(entries, indices) != reviewed:
        raise ValueError("Inputs changed")
    lines = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    if len(lines) % 2 or len(lines) > len(indices) * 2:
        raise ValueError("Incomplete or excessive requests")
    rows = {}
    for j in range(0, len(lines), 2):
        first, last = lines[j : j + 2]
        i = indices[j // 2]
        if (
            first["state"] != "started"
            or last["state"] != "finished"
            or any(
                x["index"] != i or x["sha256"] != pack_hash(entries[str(i)]["body"])
                for x in [first, last]
            )
            or first["utc"] != last["utc"]
            or last.get("stop")
            and j + 2 < len(lines)
        ):
            raise ValueError("Ledger mismatch")
        if "selection" in last:
            validate(last["selection"], entries[str(i)]["items"])
        rows[i] = last
    return rows


def rank(matches):
    return next((k for k, value in enumerate(matches, 1) if value), 0)


def selected(value):
    if not value or value["status"] == "insufficient":
        return [], []
    blocked = set(value["inapplicable"] + value["conflicts"])
    return [
        k
        for k in dict.fromkeys(value["primary"] + value["conditions"] + value["ranked"])
        if k not in blocked
    ], sorted(blocked)


def merge(keys, docs, meaning, items, promote, exclude, lookup):
    start = perf_counter()
    front = [items[k]["key"] for k in promote]
    moved = {*front, *(items[k]["key"] for k in exclude)}
    combined = front + [k for k in keys if k not in moved]
    spans = [lookup[k] for k in combined]
    versions = list(dict.fromkeys(lookup[k].source.version for k in front))
    priority = {v: i for i, v in enumerate(versions)}
    documents = sorted(docs, key=lambda doc: priority.get(doc.id, len(versions)))
    results = select_passages(spans, meaning)
    return (
        [doc.id for doc in documents],
        [r.evidence for r in results],
        round((perf_counter() - start) * 1000, 2),
    )


def hits(doc, passage):
    return {
        "doc30": 0 < doc <= 30,
        "doc5": 0 < doc <= 5,
        "package": 0 < passage <= 24,
        "p1": passage == 1,
        "p5": 0 < passage <= 5,
    }


def grade(case, baseline, state, lookup, entry, row):
    name = case["id"]
    pool = state["pools"][name]
    keys = order(state, name)
    spans = [lookup[k] for k in keys]
    meaning = interpret_documentary_query(case["query"])
    docs = document_order([RankedVersion(**doc) for doc in pool["documents"]], spans, meaning)
    items = entry["items"]
    sent = json.loads(entry["body"]["messages"][1]["content"])
    if sent["question"] != case["query"] or sent["evidence"] != {
        k: [v["heading"], v["anchor"]] for k, v in items.items()
    }:
        raise ValueError("The graded evidence does not match the reviewed payload")
    for k, v in items.items():
        if (
            k != "P" + digest((v["key"] + v["anchor"]).encode())[:5]
            or v["key"] not in keys
            or v["anchor"] not in clean(lookup[v["key"]].quote)
        ):
            raise ValueError("Cannot resolve evidence")
    labels = case["expect"]["evidence"]
    versions = {label["version_id"] for label in labels}
    source = {code: lookup[item["key"]].source.version for code, item in items.items()}
    correct = {
        k
        for k, item in items.items()
        if any(
            source[k] == label["version_id"]
            and fold(label["passage"]) in fold(item["anchor"])
            and (not label.get("evidence_id") or label["evidence_id"] == lookup[item["key"]].row.id)
            for label in labels
        )
    }
    selection = row.get("selection")
    promoted, blocked = selected(selection)
    supporting = selection["primary"] + selection["conditions"] if selection else []
    result = {
        "id": name,
        "form": case["form"],
        "authority": case["authority"],
        "pool_rank": rank(supports(p, case) for p in spans),
        "input_count": len(items),
        "input_rank": rank(k in correct for k in items),
        "primary_or_condition_hit": bool(correct.intersection(supporting)),
        "selected_anchor_rank": rank(k in correct for k in promoted),
        "selected_count": len(supporting),
        "selected_label_matches": len(correct.intersection(supporting)),
        "selected_version_matches": sum(source[k] in versions for k in supporting),
        "first_primary_version_match": bool(supporting) and source[supporting[0]] in versions,
        "primary_label_matches": [k for k in supporting if k in correct],
        "request": row,
        "pack_ms": entry["pack_ms"],
    }
    for mode, front, excluded in [
        ("D", [], []),
        ("shortlist", list(items), []),
        ("hybrid", promoted, blocked),
    ]:
        documents, package, ms = merge(keys, docs, meaning, items, front, excluded, lookup)
        doc = rank(v in versions for v in documents)
        passage = rank(supports(p, case) for p in package)
        if mode == "D" and (doc, passage, result["pool_rank"]) != (
            baseline["document_rank"],
            baseline["passage_rank"],
            baseline["pool_rank"],
        ):
            raise ValueError(f"Baseline mismatch {name}")
        latency = baseline["latency_ms"]
        if mode != "D":
            latency += entry["pack_ms"] + ms
        if mode == "hybrid":
            latency += row["model_ms"]
        result[mode] = {
            "document_rank": doc,
            "passage_rank": passage,
            "replay_ms": round(latency, 2),
        }
    return result


def metrics(rows):
    out = {
        "cases": len(rows),
        "pool": sum(bool(r["pool_rank"]) for r in rows),
        "input": sum(bool(r["input_rank"]) for r in rows),
        "selected_support": sum(r["primary_or_condition_hit"] for r in rows),
        "model_only_p1": sum(r["selected_anchor_rank"] == 1 for r in rows),
        "model_only_p5": sum(0 < r["selected_anchor_rank"] <= 5 for r in rows),
        "valid": sum("selection" in r["request"] for r in rows),
    }
    for mode in ("D", "shortlist", "hybrid"):
        counts = Counter()
        for r in rows:
            counts.update(hits(r[mode]["document_rank"], r[mode]["passage_rank"]))
        out[mode] = {name: int(count) for name, count in counts.items()}
    return out


def report(rows):
    summary = metrics(rows)
    for key in ("form", "authority"):
        summary[key] = {
            group: metrics([r for r in rows if r[key] == group])
            for group in sorted({r[key] for r in rows})
        }
    for k in (
        "selected_count",
        "selected_label_matches",
        "selected_version_matches",
        "first_primary_version_match",
        "input_count",
    ):
        summary[k] = sum(r[k] for r in rows)
    summary["latency_ms"] = {
        mode: times([r[mode]["replay_ms"] for r in rows]) for mode in ("D", "shortlist", "hybrid")
    }
    summary["latency_ms"]["model"] = times([r["request"]["model_ms"] for r in rows])
    summary["latency_ms"]["packing"] = times([r["pack_ms"] for r in rows])
    summary["tokens"] = {
        k: sum(r["request"].get("usage", {}).get(k) or 0 for r in rows)
        for k in (
            "prompt_tokens",
            "completion_tokens",
            "reasoning_tokens",
            "total_tokens",
        )
    }
    return summary


def local_comparison(state, baseline, cases, indices, lookup):
    path = CHECKPOINTS / "selector-local-only.json"
    if path.exists():
        if (
            digest(path.read_bytes())
            != "1e6543bd8a792c396821ac9353040489a135733e23261a6521c1f4c03ed73a97"
        ):
            raise ValueError("Unverified local comparison checkpoint")
        rows = load(path)
        if [r["id"] for r in rows] != [cases[i]["id"] for i in indices]:
            raise ValueError("Different local diagnostic")
        return rows
    import tiktoken

    encoder = tiktoken.get_encoding("o200k_base")
    rows = []
    for i in indices:
        case = cases[i]
        entry = pack(records(state, case["id"], lookup), case["query"], "", encoder)
        measured = grade(case, baseline[i], state, lookup, entry, {"model_ms": 0})
        rows.append({k: measured[k] for k in ("id", "input_rank", "pack_ms", "shortlist")})
    return rows


def score():
    state, baseline = check_state()
    data = load(INPUT)
    cases = load(HERE / "pilot-fixture.json")["cases"]
    entries = data["entries"]
    requests = read_ledger(LEDGER, entries, data["diagnostic"], REVIEWED)
    engine = connect()
    try:
        lookup = archive_spans(engine, state["identity"])
        snapshot = integrity(engine)
        if snapshot != load(CHECKPOINTS / "closing-integrity.json")["snapshot"]:
            raise ValueError("Archive integrity differs")
    finally:
        engine.dispose()
    rows = [
        grade(cases[i], baseline[i], state, lookup, entries[str(i)], req)
        for i, req in requests.items()
    ]
    results = {
        "snapshot": snapshot,
        "local_without_gloss": local_comparison(state, baseline, cases, data["diagnostic"], lookup),
        "model": MODEL,
        "scope": "exposed development diagnostic",
        "spend_usd": 0,
        "frozen_pool_sha256": POOL_DIGEST,
        "reviewed_map_sha256": REVIEWED,
        "ledger_sha256": digest(LEDGER.read_bytes()),
        "protocol_sha256": digest((HERE / "selector-protocol.md").read_bytes()),
        "planned": len(data["diagnostic"]),
        "observations": report(rows),
        "rows": rows,
    }
    (HERE / "selector-results.json").write_text(
        json.dumps(results, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(
        json.dumps(
            {k: v for k, v in results["observations"].items() if k not in ("form", "authority")}
        )
    )


if __name__ == "__main__":
    score()

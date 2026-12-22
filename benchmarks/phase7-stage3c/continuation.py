"""Replay an identical frozen pool for passage selection and bounded reranking."""

import argparse
import json
from dataclasses import asdict
from hashlib import file_digest, sha256
from statistics import median, quantiles
from time import monotonic, process_time

import numpy as np
from app.ingestion.__main__ import save
from app.knowledge.__main__ import connect
from app.knowledge.document_evidence import EvidencePackage
from app.knowledge.documentary_query import interpret_documentary_query
from app.knowledge.retrieval_catalogue import RankedVersion
from cohort import archive
from models import load_encoder, peak_rss_bytes
from pilot import CHECKPOINTS, HERE, DirectSearch, evaluate, summary
from reranking import PassageReranker, document_order
from scorecard import load, qualification
from selection import select_passages, selected_overlaps

DEPTHS = (10, 20, 30, 48, 64, 96, 160)
MODES = ("original", "normalized", "combined")
GATES = {"document": 5, "pool": 0, "package": 24, "passage": 5}


class CapturingEncoder:
    def __init__(self, encoder):
        self.encoder = encoder
        self.vector = None

    def encode(self, values, prefix):
        encoded = self.encoder.encode(values, prefix)
        self.vector = np.asarray(encoded[0]).tolist()
        return encoded


def capture_pool(engine, search, recorder, case, reference):
    recorder.vector = None
    frozen = {}

    def fetch(request):
        package, trace, pool = search.query(engine, request)
        frozen.update(
            documents=[asdict(doc) for doc in package.documents],
            pool=[span.key for span in pool],
            vector=recorder.vector,
            exact_rows=bool(trace.get("exact_rows")),
            **selected_overlaps(package.results),
        )
        return package, trace, pool

    graded = evaluate(case, fetch)
    if any(
        graded[key] != reference[key]
        for key in ("document_rank", "passage_rank", "pool_rank", "status")
    ):
        raise ValueError(f"Candidate pool replay differs from the frozen baseline for {case['id']}")
    return {**frozen, "baseline": graded}


def grade(case, baseline, documents, ranked, meaning, *, added_ms=0.0, added_cpu=0.0):
    started, cpu = monotonic(), process_time()
    results = select_passages(ranked, meaning)
    package = EvidencePackage(baseline["status"], documents, results)
    elapsed, cpu_ms = (monotonic() - started) * 1000, (process_time() - cpu) * 1000
    result = evaluate(case, lambda _: (package, {}, ranked))
    result.update(
        latency_ms=round(baseline["latency_ms"] + added_ms + elapsed, 2),
        client_cpu_ms=round(baseline["client_cpu_ms"] + added_cpu + cpu_ms, 2),
        incremental_ms=round(added_ms + elapsed, 2),
        **selected_overlaps(results),
    )
    if bool(result["pool_rank"]) != bool(baseline["pool_rank"]):
        raise ValueError(f"Candidate membership changed for {case['id']}")
    return result


def package_time_grade(case, entry, lookup):
    baseline = entry["baseline"]
    if entry["exact_rows"]:
        return {
            **baseline,
            "incremental_ms": 0,
            "exact_duplicate_windows": entry["exact_duplicate_windows"],
            "substantially_overlapping_windows": entry["substantially_overlapping_windows"],
        }
    scope = interpret_documentary_query(case["query"])
    docs = [RankedVersion(**row) for row in entry["documents"]]
    return grade(case, baseline, docs, [lookup[key] for key in entry["pool"]], scope)


def rerank_case(case, entry, lookup, positions, vectors, encoder, depth):
    if entry["exact_rows"]:
        unchanged = package_time_grade(case, entry, lookup)
        return {mode: {"row": unchanged, "prefix": []} for mode in MODES}
    baseline = entry["baseline"]
    docs = [RankedVersion(**row) for row in entry["documents"]]
    pool = [lookup[key] for key in entry["pool"]]
    prefix, tail = pool[:depth], pool[depth:]
    if not prefix:
        empty = grade(case, baseline, docs, pool, interpret_documentary_query(case["query"]))
        return {mode: {"row": empty, "prefix": []} for mode in MODES}

    started, cpu = monotonic(), process_time()
    meaning = interpret_documentary_query(case["query"])
    original = np.asarray(entry["vector"], dtype=np.float32)
    canonical = original
    if meaning.canonical != meaning.original:
        canonical = np.asarray(encoder.encode([meaning.canonical], "query")[0], dtype=np.float32)
    encode_ms, encode_cpu = (monotonic() - started) * 1000, (process_time() - cpu) * 1000
    starts, cpus = monotonic(), process_time()
    features = PassageReranker(
        prefix,
        vectors[[positions[key] for key in entry["pool"][:depth]]],
        original,
        canonical,
        meaning,
    )
    common_ms, common_cpu = (monotonic() - starts) * 1000, (process_time() - cpus) * 1000
    results = {}
    for mode in MODES:
        started, cpu = monotonic(), process_time()
        ranked = features.rank(mode) + tail
        extra_ms = (monotonic() - started) * 1000 + common_ms
        extra_cpu = (process_time() - cpu) * 1000 + common_cpu
        # Construction above computes both semantic views once for the three ablations.
        # Only views that consume the extra encoder call include that call in their latency.
        if mode != "original":
            extra_ms += encode_ms
            extra_cpu += encode_cpu
        results[mode] = {
            "row": grade(
                case, baseline, docs, ranked, meaning, added_ms=extra_ms, added_cpu=extra_cpu
            ),
            "prefix": [span.key for span in ranked[: len(prefix)]],
        }
    return results


def grade_documents(case, entry, reranked, lookup):
    row = dict(reranked["row"])
    if entry["exact_rows"] or not reranked["prefix"]:
        return row
    docs = [RankedVersion(**value) for value in entry["documents"]]
    ranked = [lookup[key] for key in reranked["prefix"] + entry["pool"][len(reranked["prefix"]) :]]
    started, cpu = monotonic(), process_time()
    meaning = interpret_documentary_query(case["query"])
    order = document_order(docs, ranked, meaning)
    elapsed, cpu_ms = (monotonic() - started) * 1000, (process_time() - cpu) * 1000
    labels = {e["version_id"] for e in case["expect"]["evidence"]}
    row["document_rank"] = next((i for i, doc in enumerate(order, 1) if doc.id in labels), 0)
    row["latency_ms"] = round(row["latency_ms"] + elapsed, 2)
    row["incremental_ms"] = round(row["incremental_ms"] + elapsed, 2)
    row["client_cpu_ms"] = round(row["client_cpu_ms"] + cpu_ms, 2)
    return row


def hits(row):
    return {
        "document": 0 < row["document_rank"] <= GATES["document"],
        "pool": bool(row["pool_rank"]),
        "package": 0 < row["passage_rank"] <= GATES["package"],
        "passage": 0 < row["passage_rank"] <= GATES["passage"],
    }


def aggregate(rows):
    metrics = summary(rows)
    for field in ("document", "passage"):
        metrics[field] = {str(key): value for key, value in metrics[field].items()}
    return {**metrics, "candidate_recall": sum(bool(row["pool_rank"]) for row in rows)}


def result_set(rows, before):
    reference = {row["id"]: hits(row) for row in before}
    changed = {"improved": {}, "regressed": {}}
    for field in GATES:
        for direction, want in (("improved", True), ("regressed", False)):
            changed[direction][field] = [
                row["id"]
                for row in rows
                if hits(row)[field] == want and reference[row["id"]][field] != want
            ]
    incremental = [row.get("incremental_ms", 0) for row in rows]
    return {
        "summary": aggregate(rows),
        "by_form": {
            key: aggregate([row for row in rows if row["form"] == key])
            for key in sorted({row["form"] for row in rows})
        },
        "by_authority": {
            key: aggregate([row for row in rows if row["authority"] == key])
            for key in sorted({row["authority"] for row in rows})
        },
        "changes_vs_previous": changed,
        "incremental_ms": {
            "median": round(median(incremental), 2),
            "p95": round(quantiles(incremental, n=20, method="inclusive")[-1], 2),
        },
        "rows": rows,
    }


def run(engine, configuration, stage):
    fixture = load(HERE / "pilot-fixture.json")
    reference = load(CHECKPOINTS / f"{configuration}-result.json")
    if len(reference["rows"]) != len(fixture["cases"]):
        raise ValueError("A complete embedding evaluation is required")
    cohort, _, _, _, _, enriched, fees = archive(engine, include_stored_vectors=False)
    if fixture["cohort_sha256"] != cohort["sha256"]:
        raise ValueError("The current archive differs from the frozen cohort")
    checkpoint_path = CHECKPOINTS / f"continuation-{configuration}.json"
    matrix_path = CHECKPOINTS / f"{configuration}-matrix.npy"
    manifest = load(CHECKPOINTS / f"{configuration}-matrix.json")
    with matrix_path.open("rb") as stream:
        digest = file_digest(stream, "sha256").hexdigest()
    paths = [
        HERE / file for file in ("cohort.py", "continuation.py", "selection.py", "reranking.py")
    ]
    identity = {
        **reference["identity"],
        "matrix_sha256": digest,
        "continuation_sha256": sha256(b"".join(file.read_bytes() for file in paths)).hexdigest(),
    }
    state = (
        load(checkpoint_path)
        if checkpoint_path.exists()
        else {"identity": identity, "pools": {}, "selection": {}, "reranked": {}}
    )
    if (
        state["identity"] != identity
        or manifest["identity"]["cohort"] != cohort["sha256"]
        or manifest["completed"] != len(enriched)
    ):
        raise ValueError("The candidate cache or completed matrix has a different identity")
    spans, representations = zip(*enriched, strict=True)
    positions = {span.key: i for i, span in enumerate(spans)}
    lookup = {span.key: span for span in spans}
    lookup.update((candidate.evidence.key, candidate.evidence) for candidate in fees.results)
    vectors = np.load(matrix_path, mmap_mode="r")
    encoder, model = load_encoder(configuration)
    recorder = CapturingEncoder(encoder)
    search = DirectSearch(spans, representations, vectors, recorder)
    references = {row["id"]: row for row in reference["rows"]}
    for case in fixture["cases"]:
        case_id = case["id"]
        if case_id not in state["pools"]:
            state["pools"][case_id] = capture_pool(
                engine, search, recorder, case, references[case_id]
            )
            save(checkpoint_path, state)
        if case_id not in state["selection"]:
            state["selection"][case_id] = package_time_grade(case, state["pools"][case_id], lookup)
            save(checkpoint_path, state)

    before = [row["baseline"] for row in state["pools"].values()]
    selection = list(state["selection"].values())
    depth_hits = {depth: sum(0 < row["pool_rank"] <= depth for row in before) for depth in DEPTHS}
    depth = next((depth for depth in DEPTHS if depth_hits[depth] >= 40), DEPTHS[-1])
    output = {
        "identity": identity,
        "model": model,
        "depth_oracle": depth_hits,
        "selected_depth": depth,
        "full_pool_recall": sum(bool(row["pool_rank"]) for row in before),
        "baseline_redundancy": {
            key: sum(bool(row[key]) for row in state["pools"].values())
            for key in ("exact_duplicate_windows", "substantially_overlapping_windows")
        },
        "stages": {"A": result_set(before, before), "B": result_set(selection, before)},
    }
    print(
        json.dumps(
            {"isolated_selection": output["stages"]["B"]["summary"], "depth_oracle": depth_hits}
        ),
        flush=True,
    )
    if stage == "rerank":
        for case in fixture["cases"]:
            case_id = case["id"]
            if case_id not in state["reranked"]:
                state["reranked"][case_id] = rerank_case(
                    case, state["pools"][case_id], lookup, positions, vectors, encoder, depth
                )
                save(checkpoint_path, state)
        output["stages"].update(
            (mode, result_set([row[mode]["row"] for row in state["reranked"].values()], selection))
            for mode in MODES
        )
        winner = max(
            MODES,
            key=lambda mode: (
                output["stages"][mode]["summary"]["passage"]["5"],
                output["stages"][mode]["summary"]["passage"]["24"],
                -output["stages"][mode]["summary"]["latency_ms"]["p95"],
            ),
        )
        output["selected_representation"] = winner
        output["stages"]["D"] = result_set(
            [
                grade_documents(
                    case, state["pools"][case["id"]], state["reranked"][case["id"]][winner], lookup
                )
                for case in fixture["cases"]
            ],
            output["stages"][winner]["rows"],
        )
    comparison = load(CHECKPOINTS / "A-result.json")
    for name, result in output["stages"].items():
        result["qualification"] = qualification(result, comparison, fixture["thresholds"])
        result["qualification"]["candidate_recall_40"] = result["summary"]["candidate_recall"] >= 40
        result["qualification"]["document_recall_preserved_41"] = (
            result["summary"]["document"]["30"] >= 41
        )
        print(name, json.dumps(result["summary"]), result["incremental_ms"], flush=True)
    output["peak_rss_bytes"] = peak_rss_bytes()
    save(CHECKPOINTS / f"continuation-{stage}-result.json", output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("configuration", choices=("C", "D"))
    parser.add_argument("stage", choices=("selection", "rerank"))
    args = parser.parse_args()
    database = connect()
    try:
        run(database, args.configuration, args.stage)
    finally:
        database.dispose()

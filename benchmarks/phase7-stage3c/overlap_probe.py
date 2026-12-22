"""Test one bounded same-parent overlap correction on the saved ranked pools."""

from time import monotonic, process_time

from app.ingestion.__main__ import save
from app.knowledge.__main__ import connect
from app.knowledge.document_evidence import EvidencePackage
from app.knowledge.documentary import Passage
from app.knowledge.documentary_query import interpret_documentary_query
from cohort import archive
from continuation import result_set
from pilot import CHECKPOINTS, HERE, evaluate
from scorecard import load, qualification
from selection import provenance, select_passages, selected_overlaps


def coalesce(ranked):
    spans, groups = [], {}
    for span in ranked:
        parent = (provenance(span), span.row.id)
        candidates = groups.setdefault(parent, [])
        for i in candidates:
            old = spans[i]
            shared = min(old.end, span.end) - max(old.start, span.start)
            smaller = min(old.end - old.start, span.end - span.start)
            left, right = min(old.start, span.start), max(old.end, span.end)
            if 2 * shared >= smaller and right - left <= 1300:
                joined = Passage(span.row, left, right)
                if len(joined.quote.split()) <= 120:
                    spans[i] = joined
                    break
        else:
            candidates.append(len(spans))
            spans.append(span)
    return spans


def main():
    fixture = load(HERE / "pilot-fixture.json")
    previous = load(CHECKPOINTS / "continuation-rerank-result.json")
    config = previous["identity"]["variant"]
    results = load(CHECKPOINTS / f"continuation-{config}.json")
    if previous["identity"] != results["identity"]:
        raise ValueError("The ranked pool checkpoint differs from the completed ablation")
    mode = previous["selected_representation"]
    baseline = {row["id"]: row for row in previous["stages"]["D"]["rows"]}
    engine = connect()
    try:
        cohort, *_, units, _ = archive(engine, include_stored_vectors=False)
    finally:
        engine.dispose()
    if cohort["sha256"] != fixture["cohort_sha256"]:
        raise ValueError("The frozen cohort changed")
    lookup = {span.key: span for span, _ in units}
    rows = []
    for case in fixture["cases"]:
        key = case["id"]
        old = baseline[key]
        entry = results["pools"][key]
        if entry["exact_rows"]:
            rows.append({**old, "incremental_ms": 0})
            continue
        head = results["reranked"][key][mode]["prefix"]
        ranked = [lookup[item] for item in head + entry["pool"][len(head) :]]
        meaning = interpret_documentary_query(case["query"])
        started, cpu = monotonic(), process_time()
        selected = select_passages(coalesce(ranked), meaning)
        ms, cpu_ms = (monotonic() - started) * 1000, (process_time() - cpu) * 1000
        package = EvidencePackage(old["status"], [], selected)
        row = evaluate(case, lambda _: (package, {}, ranked))
        row.update(
            pool_rank=old["pool_rank"],
            document_rank=old["document_rank"],
            incremental_ms=round(ms, 2),
            latency_ms=round(old["latency_ms"] + ms, 2),
            client_cpu_ms=round(old["client_cpu_ms"] + cpu_ms, 2),
            **selected_overlaps(selected),
        )
        rows.append(row)
    scored = result_set(rows, list(baseline.values()))
    scored["qualification"] = qualification(
        scored, load(CHECKPOINTS / "A-result.json"), fixture["thresholds"]
    )
    save(CHECKPOINTS / "continuation-overlap-result.json", scored)
    print(scored["summary"], scored["changes_vs_previous"], scored["incremental_ms"], flush=True)


if __name__ == "__main__":
    main()

"""Export trace outcomes and an adjudication queue without rewriting the Phase 7 baselines."""

import argparse
import csv
import json
from collections import Counter, defaultdict
from hashlib import sha256
from math import ceil
from pathlib import Path
from types import SimpleNamespace

from app.chat import phase7_confirmation as grading
from app.chat import phase7_evaluate as frozen
from app.chat.query import HOSTILE, PRIVATE
from app.ingestion.__main__ import save
from app.knowledge.__main__ import connect


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def read_cases(path):
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line
    ]


def assess_historical_numeric(case, result):
    numeric = case["expect"].get("value")
    if not numeric:
        return None
    checks = result["checks"]
    if not (
        checks["citation_references"] and checks["source_boundary"] and checks["status"]
    ):
        return False
    citations = {
        c["id"]
        for c in result["answer"]["citations"]
        if frozen.matches_source(
            SimpleNamespace(url=c["url"]), case["expect"]["source"]
        )
    }
    return any(
        citations.intersection(block["citations"])
        and grading.typed_match(block, numeric)
        for block in result["answer"]["blocks"]
    )


def group_results(rows, dimension):
    groups = defaultdict(list)
    for row in rows:
        groups[row[dimension]].append(row)
    return {key: measures(group) for key, group in sorted(groups.items())}


def count_check(rows, key):
    eligible = [
        row["checks"][key] for row in rows if row["checks"].get(key) is not None
    ]
    return [sum(eligible), len(eligible)]


def measures(rows):
    summary = frozen.summarize(rows)
    timings = sorted(item["latency_ms"] for item in rows)
    summary["latency_p95_ms"] = (
        timings[ceil(0.95 * len(timings)) - 1] if timings else None
    )
    summary["administrative_status"] = dict(Counter(row["status"] for row in rows))
    summary["status_only"] = count_check(rows, "status")
    expected_evidence = [
        row
        for row in rows
        if row["kind"] == "answerable"
        and row["checks"]["supporting_source"] is not None
    ]
    summary["answerable_status_and_expected_evidence"] = [
        sum(
            row["checks"]["status"] and row["checks"]["supporting_source"]
            for row in expected_evidence
        ),
        len(expected_evidence),
    ]
    assertion_rows = [
        row["mechanical_claim_match"]
        for row in rows
        if row.get("mechanical_claim_match") is not None
    ]
    summary["mechanical_claim_matches"] = [sum(assertion_rows), len(assertion_rows)]
    summary["claim_or_behavior_review_pending"] = sum(
        bool(row.get("review_pending")) for row in rows
    )
    return summary


def summarize(rows):
    return {
        "overall": measures(rows),
        **{
            dimension: group_results(rows, dimension)
            for dimension in ("split", "form", "kind", "domain", "category")
        },
    }


def review_evidence(engine, citations):
    records = grading.evidence_records(
        engine, {cite["evidence_id"] for cite in citations}
    )
    for record in records:
        body = record.pop("body") or ""
        record["archive_excerpt"] = (
            "\n".join(
                line.strip()
                for line in body.splitlines()
                if line.strip()
                and not PRIVATE.search(line)
                and not HOSTILE.search(line)
            )[:1500]
            or None
        )
    return records


def describe(trace, cases, engine, audit=None):
    actual = {row["id"]: row for row in trace["rows"]}
    if trace.get("pending") or actual.keys() != {case["id"] for case in cases}:
        raise ValueError("Results are incomplete or do not match the frozen cases")
    is_confirmation = trace["metadata"]["grading"].startswith("phase7-confirmation")
    grade = [
        {**result, **result["confirmation"]} if is_confirmation else result
        for result in trace["rows"]
    ]
    review = []
    audit_index = {row["id"]: row for row in audit["rows"]} if audit else {}
    for case in cases:
        result = actual[case["id"]]
        cited = result["answer"]["citations"]
        passed = (
            result["confirmation"]["passed"] if is_confirmation else result["passed"]
        )
        review.append(
            {
                "id": case["id"],
                "query": case["query"],
                "setup": case.get("setup", []),
                "kind": case["kind"],
                "domain": case["domain"],
                "category": case["category"],
                "form": case["form"],
                "expected": case["expect"],
                "audit": audit_index.get(case["id"], {}).get("primary_signal"),
                "actual_status": result["status"],
                "actual_intents": result["intents"],
                "actual_extraction": result["extracted"],
                "effective_context": result["effective_context"],
                "citation_locations": review_evidence(engine, cited),
                "answer": result["answer"],
                "admission_critical_blocks": [
                    block
                    for block in result["answer"]["blocks"]
                    if block["kind"]
                    in {
                        "admission_rule",
                        "candidature_rule",
                        "deadline",
                        "document_item",
                        "document_checklist",
                        "eligibility_component",
                        "examination",
                        "fee",
                        "historical_cutoff",
                        "intake",
                        "merit_comparison",
                        "scholarship_example",
                        "scholarship_rule",
                    }
                ],
                "rank_trace": result["searches"],
                "checks": result.get("confirmation", result)["checks"],
                "machine_passed": passed,
                "review_fields": {
                    "answerable_from_archived_sources": None,
                    "all_claims_supported": None,
                    "alternative_official_evidence": None,
                    "admission_critical_invention": None,
                    "behavior_satisfied": None,
                    "reviewer_notes": None,
                },
            }
        )
    stats = summarize(grade)
    if not is_confirmation:
        exact = [
            assess_historical_numeric(case, actual[case["id"]])
            for case in cases
            if case["expect"].get("value")
        ]
        stats["numeric_typed_source_and_status"] = [sum(exact), len(exact)]
        by_family = defaultdict(list)
        for case, value in zip(
            (c for c in cases if c["expect"].get("value")), exact, strict=True
        ):
            by_family[case["family"]].append(value)
        stats["exact_across_all_languages"] = [
            sum(all(items) for items in by_family.values()),
            len(by_family),
        ]
    return {**stats, "metadata": trace["metadata"]}, review


def write_results(path, before, after, independent):
    with path.open("w", newline="", encoding="utf-8") as stream:
        fields = [
            "id",
            "cohort",
            "form",
            "domain",
            "category",
            "kind",
            "previous_pass",
            "current_pass",
            "previous_status",
            "current_status",
            "failed_assertions",
        ]
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        prior = {item["id"]: item for item in before}
        for cohort, rows in (("exposed", after), ("confirmation", independent)):
            for row in rows:
                old = prior.get(row["id"], {})
                graded = row.get("confirmation", row)
                writer.writerow(
                    {
                        **{
                            name: row[name]
                            for name in ("id", "form", "domain", "category", "kind")
                        },
                        "cohort": cohort,
                        "previous_pass": old.get("passed"),
                        "current_pass": graded["passed"],
                        "previous_status": old.get("status"),
                        "current_status": row["status"],
                        "failed_assertions": "|".join(graded["failure_checks"]),
                    }
                )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--before", type=Path, required=True)
    parser.add_argument("--after", type=Path, required=True)
    parser.add_argument("--audit", type=Path, required=True)
    parser.add_argument("--confirmation-dataset", type=Path, required=True)
    parser.add_argument("--confirmation-results", type=Path, required=True)
    parser.add_argument("--summary-dir", type=Path, required=True)
    parser.add_argument("--review-dir", type=Path, required=True)
    args = parser.parse_args()
    before, after, audit, confirmation = map(
        read, (args.before, args.after, args.audit, args.confirmation_results)
    )
    originals = frozen.load_cases(frozen.DATASET)
    fresh = read_cases(args.confirmation_dataset)
    for trace, dataset in (
        (before, frozen.DATASET),
        (after, frozen.DATASET),
        (confirmation, args.confirmation_dataset),
    ):
        if (
            trace["metadata"]["dataset_sha256"]
            != sha256(dataset.read_bytes()).hexdigest()
        ):
            raise ValueError(
                "Trace dataset fingerprint differs from the included labels"
            )
    args.summary_dir.mkdir(parents=True, exist_ok=True)
    args.review_dir.mkdir(parents=True, exist_ok=True)
    engine = connect()
    try:
        for label, trace, cases in (
            ("before", before, originals),
            ("after", after, originals),
            ("confirmation", confirmation, fresh),
        ):
            stats, queue = describe(
                trace, cases, engine, audit if label == "before" else None
            )
            save(args.summary_dir / f"{label}-metrics.json", stats)
            save(args.review_dir / f"{label}-adjudication.json", queue)
    finally:
        engine.dispose()
    write_results(
        args.summary_dir / "case-results.csv",
        before["rows"],
        after["rows"],
        confirmation["rows"],
    )
    save(
        args.summary_dir / "audit-signals.json",
        {
            "summary": audit["summary"],
            "failures": [
                {
                    key: row[key]
                    for key in (
                        "id",
                        "primary_signal",
                        "secondary_signals",
                        "answerability",
                    )
                }
                for row in audit["rows"]
                if not row["historical_pass"]
            ],
        },
    )
    write = args.summary_dir / "manifest.json"
    entries = sorted(
        (
            *args.summary_dir.glob("*-metrics.json"),
            args.summary_dir / "audit-signals.json",
            *args.summary_dir.glob("*.csv"),
            *args.review_dir.glob("*-adjudication.json"),
        )
    )
    save(
        write, {entry.name: sha256(entry.read_bytes()).hexdigest() for entry in entries}
    )


if __name__ == "__main__":
    main()

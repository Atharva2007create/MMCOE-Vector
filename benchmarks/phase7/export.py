"""Publish compact, sanitised baseline and final grades for the frozen Phase 7 set."""

import csv
import json
from collections import Counter
from hashlib import sha256
from pathlib import Path
from statistics import median

DIRECTORY = Path(__file__).resolve().parent
LOCAL = DIRECTORY.parents[1] / "data" / "reports"
DATASET = DIRECTORY / "scenarios.jsonl"


def read(name):
    return json.loads((LOCAL / name).read_text(encoding="utf-8"))


def counts(values):
    scored = [value for value in values if value is not None]
    return [sum(value is True for value in scored), len(scored)]


def summary(rows):
    checks = [row["checks"] for row in rows]
    factual = [row for row in rows if row["kind"] == "answerable"]
    eligible = [row["retrieval"] for row in rows if row["retrieval"] is not None]
    ranked = [min(row["ranks"], default=0) for row in eligible]
    return {
        "scenario_pass": counts(row["passed"] for row in rows),
        "answerable_status_and_labelled_evidence": counts(
            row["checks"]["status"]
            and row["checks"]["supporting_source"]
            and row["checks"]["numeric"] is not False
            for row in factual
        ),
        "checks": {
            key: counts(check.get(key) for check in checks)
            for key in (checks[0] if checks else {})
        },
        "statuses": dict(Counter(row["status"] for row in rows)),
        "citation_bearing_cases": sum(bool(row["source_ids"]) for row in rows),
        "citation_references": sum(len(row["source_ids"]) for row in rows),
        "failure_checks": dict(
            Counter(key for row in rows for key in row["failure_checks"])
        ),
        "retrieval": {
            **{
                f"hit@{k}": [sum(0 < rank <= k for rank in ranked), len(ranked)]
                for k in (1, 3, 5, 10)
            },
            "mrr_at_10": sum(1 / rank for rank in ranked if rank) / len(ranked)
            if ranked
            else None,
            "median_ms": median(row["ms"] for row in eligible) if eligible else None,
        },
        "chat_median_ms": median(row["latency_ms"] for row in rows) if rows else None,
    }


def cohort_report(rows):
    return {
        "all": summary(rows),
        **{
            key: {
                label: summary([row for row in rows if row[key] == label])
                for label in sorted({row[key] for row in rows})
            }
            for key in ("split", "form", "kind")
        },
        "held_out_forms": {
            form: summary(
                [
                    row
                    for row in rows
                    if row["split"] == "held-out" and row["form"] == form
                ]
            )
            for form in sorted({row["form"] for row in rows})
        },
    }


def main():
    original = read("phase7-original.json")
    final = read("phase7-final.json")
    fingerprint = sha256(DATASET.read_bytes()).hexdigest()
    cases = [
        json.loads(line) for line in DATASET.read_text(encoding="utf-8").splitlines()
    ]
    ids = {row["id"] for row in cases}
    stages = (original, final)
    for stage in stages:
        if (
            stage["metadata"]["dataset_sha256"] != fingerprint
            or len(stage["rows"]) != len(ids)
            or ids != {row["id"] for row in stage["rows"]}
            or stage["pending"]
        ):
            raise ValueError(
                "The original and final checkpoints must both cover the frozen benchmark"
            )
    index = [{row["id"]: row for row in stage["rows"]} for stage in stages]
    with (DIRECTORY / "case-results.csv").open(
        "w", newline="", encoding="utf-8"
    ) as stream:
        csv_results = csv.writer(stream)
        csv_results.writerow(
            (
                "id",
                "split",
                "form",
                "category",
                "kind",
                "original_status",
                "original_passed",
                "original_failure_checks",
                "final_status",
                "final_passed",
                "final_failure_checks",
                "original_retrieval_ranks",
                "final_retrieval_ranks",
                "final_citation_evidence_ids",
            )
        )
        for case in cases:
            before, after = (checkpoint[case["id"]] for checkpoint in index)
            csv_results.writerow(
                (
                    case["id"],
                    case["split"],
                    case["form"],
                    case["category"],
                    case["kind"],
                    before["status"],
                    before["passed"],
                    "|".join(before["failure_checks"]),
                    after["status"],
                    after["passed"],
                    "|".join(after["failure_checks"]),
                    json.dumps(before["retrieval"]["ranks"])
                    if before["retrieval"]
                    else "",
                    json.dumps(after["retrieval"]["ranks"])
                    if after["retrieval"]
                    else "",
                    "|".join(after["source_ids"]),
                )
            )
    report = {
        label: {
            "metadata": checkpoint["metadata"],
            "metrics": cohort_report(checkpoint["rows"]),
        }
        for label, checkpoint in zip(("original", "final"), stages, strict=True)
    }
    (DIRECTORY / "evaluation-summary.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8", newline="\n"
    )


if __name__ == "__main__":
    main()

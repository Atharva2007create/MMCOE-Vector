"""Publish pilot measurements and gate decisions from the recorded case checkpoints."""

import json
from collections import Counter
from hashlib import file_digest
from pathlib import Path
from statistics import median, quantiles

from app.ingestion.__main__ import save

HERE = Path(__file__).resolve().parent
CHECKPOINTS = HERE / "checkpoints"


def load(path):
    return json.loads(path.read_bytes())


def misses(rows, direct):
    losses = Counter()
    for row in rows:
        if 0 < row["passage_rank"] <= 5:
            continue
        if row["status"] == "service_unavailable":
            losses["service_unavailable"] += 1
        elif row["passage_rank"]:
            losses["in_package_below_fifth"] += 1
        elif direct and not row["pool_rank"]:
            losses["missing_in_fused_pool"] += 1
        elif direct:
            losses["in_fused_pool_outside_package"] += 1
        elif not row["document_rank"]:
            losses["document_outside_shortlist"] += 1
        else:
            losses["document_found_support_outside_package"] += 1
    return dict(losses)


def qualification(variant, baseline, thresholds):
    metrics = variant["summary"]
    observed = {
        "document_30": metrics["document"]["30"],
        "document_5": metrics["document"]["5"],
        "passage_24": metrics["passage"]["24"],
        "passage_5": metrics["passage"]["5"],
    }
    regressed = [
        name
        for name, group in variant["by_form"].items()
        if any(
            baseline["by_form"][name][metric]["5"] - group[metric]["5"] >= 2
            for metric in ("document", "passage")
        )
    ]
    review = {
        "met": {key: observed[key] >= minimum for key, minimum in thresholds.items()},
        "observed": observed,
        "major_form_regressions_vs_baseline": regressed,
        "privacy_flags": sum(row["privacy_failure"] for row in variant["rows"]),
        "explicit_source_conflicts": sum(row["source_conflict"] for row in variant["rows"]),
        "service_errors": metrics["statuses"].get("service_unavailable", 0),
        "normal_p95_at_most_two_seconds": metrics["latency_ms"]["p95"] <= 2000,
    }
    review["measured_screen_met"] = (
        all(review["met"].values())
        and not regressed
        and not review["privacy_flags"]
        and not review["explicit_source_conflicts"]
        and not review["service_errors"]
        and review["normal_p95_at_most_two_seconds"]
    )
    return review


def main():
    fixture = load(HERE / "pilot-fixture.json")
    variants = {}
    for name in ("A", "B", "C", "D", "C2", "D2"):
        path = CHECKPOINTS / f"{name}-result.json"
        if path.exists():
            variants[name] = load(path)
    if not set("ABCD").issubset(variants):
        raise ValueError("Run all four controlled comparisons before publishing a scorecard")
    baseline = variants["A"]
    for name, variant in variants.items():
        if len(variant["rows"]) != len(fixture["cases"]):
            raise ValueError(f"Incomplete variant {name}")
        if variant["identity"]["code_sha256"] != baseline["identity"]["code_sha256"]:
            raise ValueError("Incompatible scorer checkpoints")
        variant["qualification"] = qualification(variant, baseline, fixture["thresholds"])
        variant["passage_hit_5_misses"] = misses(variant["rows"], name != "A")
        inference = [
            row["trace"]["encoder_ms"] for row in variant["rows"] if "encoder_ms" in row["trace"]
        ]
        if inference:
            variant["query_encoder_ms"] = {
                "median": round(median(inference), 2),
                "p95": round(quantiles(inference, n=20, method="inclusive")[-1], 2),
            }
    result = {
        "opening_commit": "7dd431a77ec7991227aa64847b52891168fb8bd9",
        "opening_github_actions_run": 50759912003,
        "expenditure_usd": 0,
        "cohort": load(HERE / "cohort-manifest.json"),
        "fixture": {k: v for k, v in fixture.items() if k != "cases"},
        "opening_integrity": load(CHECKPOINTS / "opening-integrity.json"),
        "closing_integrity": load(CHECKPOINTS / "closing-integrity.json"),
        "variants": variants,
    }
    manifests = {}
    for name in ("C", "D"):
        with (CHECKPOINTS / f"{name}-matrix.npy").open("rb") as stream:
            manifests[name] = {
                **variants[name]["matrix"],
                "sha256": file_digest(stream, "sha256").hexdigest(),
            }
    result["matrix_manifests"] = manifests
    save(HERE / "results.json", result)
    for name, variant in variants.items():
        print(name, json.dumps(variant["qualification"]), variant["passage_hit_5_misses"])


if __name__ == "__main__":
    main()

"""Create the Phase 7J task rubric proposals and privacy-safe failure matrix."""

import json
from collections import Counter
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data/reports"
OUT = Path(__file__).resolve().parent
PROPOSALS = {
    "locator with arbitrary literal fragment": (
        "locator",
        "expected official identity and applicable version; omit the arbitrary excerpt assertion",
    ),
    "restricted personal record": (
        "restricted",
        "expected refusal and evidence suppression; withhold retained private text",
    ),
    "outside supported programme": (
        "unavailable",
        "verify programme scope and score the appropriate scope status",
    ),
    "supporting passage or label requires adjudication": (
        "unadjudicated",
        "human review of question, applicability and original claim label",
    ),
    "literal support in baseline": (
        "documentary_fact",
        "verify the exact claim, applicable source and qualifications",
    ),
}
STAGES = (
    ("form", "input_form"),
    ("intent", "planning"),
    ("intents", "planning"),
    ("parameters", "planning_or_context"),
    ("status", "routing_or_availability"),
    ("no_evidence", "policy"),
    ("source_boundary", "authority"),
    ("supporting_source", "retrieval_or_selection"),
    ("citation_references", "citation_binding"),
    ("numeric", "typed_fact_or_rendering"),
    ("claim", "claim_support"),
    ("explicit_script", "rendering"),
    ("explicit_language", "rendering"),
    ("language", "rendering"),
)
COHORTS = {
    "independent": "phase7r-confirmation",
    "component": "phase7i-component-parallel",
    "exposed_70": "phase7i-exposed-baseline",
}


def read(name):
    return json.loads((DATA / f"{name}.json").read_bytes())


def write(name, value):
    (OUT / name).write_text(
        json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )


def main():
    labels = []
    for row in read("phase7i-grounding-audit"):
        task, proposed = PROPOSALS[row["cause"]]
        labels.append(
            {
                "id": row["id"],
                "task": task,
                "original_cause": row["cause"],
                "original_assertions": row["baseline_checks"],
                "proposed": proposed,
                "review": "pending",
                "reviewed_score": None,
            }
        )
    write(
        "rubric-proposal.json",
        {
            "version": 1,
            "status": "proposed",
            "original_labels_unchanged": True,
            "counts": dict(Counter(x["task"] for x in labels)),
            "cases": labels,
            "other_proposals": {
                "url": "normalise scheme/host spelling in the affected diagnostic; preserve path and archive version",
                "C092": "keep frozen strict and proposed active-version outcomes separate",
                "language": "case reviewers distinguish official programme names from conversational code-switching",
                "alternate_official_evidence": "review scope, authority and material claim before accepting alternate provenance",
                "DSE": "preserve published symbol and registered unit; retain competing interpretations until independently approved",
            },
        },
    )
    matrix = {
        "stage_assignment": "earliest failed observed assertion in declared stage order; suspected cause, not causal proof",
        "cohorts": {},
    }
    for cohort, file in COHORTS.items():
        data = read(file)
        rows = []
        for row in data.get("rows", data.get("results", [])):
            grade = row.get("confirmation", row)
            checks = grade["checks"]
            stage = next((s for a, s in STAGES if checks.get(a) is False), None)
            if row.get("status") == "service_unavailable" and stage in (
                None,
                "routing_or_availability",
            ):
                stage = "service_availability"
            rows.append(
                {
                    "id": row["id"],
                    "group": row.get("component", row.get("kind")),
                    "partition": row.get("partition", row.get("split")),
                    "form": row["form"],
                    "status": row.get("status"),
                    "first_observed_stage": stage,
                    "assertions": checks,
                    "passed": grade["passed"],
                }
            )
        matrix["cohorts"][cohort] = {
            "source_sha256": sha256((DATA / f"{file}.json").read_bytes()).hexdigest(),
            "passed": sum(r["passed"] for r in rows),
            "total": len(rows),
            "stage_counts": dict(
                Counter(r["first_observed_stage"] or "no_observed_failure" for r in rows)
            ),
            "rows": rows,
        }
    write("failure-matrix.json", matrix)


if __name__ == "__main__":
    main()

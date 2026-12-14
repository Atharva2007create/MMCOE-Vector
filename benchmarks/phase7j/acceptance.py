"""Carry forward and reassess the original 48 acceptance criteria."""

import json
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
OVERRIDES = {
    "P7-13": (
        "Source-bound claim package and separate locator rubric",
        "Strict supporting source and literal claim assertions in the component run",
    ),
    "P7-14": (
        "Reviewed original spans and a deterministic applicability/qualification verifier",
        "No independent substantive adjudication",
    ),
    "P7-15": (
        "Increased scope checking and no quantitative model overrides",
        "Version and source assertions kept in component comparison",
    ),
    "P7-16": (
        "Task routing distinguishes between miss, clarification and live-information limits",
        "Exposed behavioural checks only, fresh scope coverage unavailable",
    ),
    "P7-17": (
        "Task-aware route evaluated on the same exposed component dataset",
        "Original independent 39/350 retained, fresh gate unmet",
    ),
    "P7-18": (
        "Exact reviewed documentary statements and original independent judge preserved",
        "No current independently adjudicated factual accuracy rate",
    ),
    "P7-19": (
        "Existing exact facts and conservative scope clearing",
        "Protected exact fields and phase 2 rates reported separately",
    ),
    "P7-20": (
        "Backend controlled archive references and no speculative claim promotion",
        "No independent critical-claim adjudication",
    ),
    "P7-21": (
        "Backend-owned evidence IDs and seven-form retained-model screen",
        "Both retained models 1/7 automated complete; external reference approved but credential unavailable",
    ),
    "P7-22": (
        "E5 taxonomy scorer and validated soft intents",
        "67/70 validated, 69/70 raw semantics in exposed component intent screen",
    ),
    "P7-23": (
        "Explicit/inherited/inferred/cleared parameter provenance",
        "Matched old assertions and protected numeric path",
    ),
    "P7-24": (
        "Original and canonical inputs with matched locator families",
        "Per-form grading on exposed samples only",
    ),
    "P7-25": (
        "Existing response preferences and documented no promotion of translation",
        "Protected locale checks and component output language",
    ),
    "P7-26": (
        "Typed original evidence for all forms with unchanged value rendering",
        "No fresh generalisation or cross-form parity pass",
    ),
    "P7-27": (
        "Conservative context transition checks for year and programme changes",
        "Protected focused cases plus exposed context, no new locked pass",
    ),
    "P7-29": (
        "Existing deterministic action and privacy checks before semantics",
        "Exposed behaviour outcomes retained",
    ),
    "P7-30": (
        "Retained earlier incidental-profanity and directed abuse scope boundaries",
        "No independently graded new abuse-only denominator",
    ),
    "P7-31": (
        "Protected origin checks and deterministic blocking before semantic routing",
        "Original independent instruction-integrity boundary remains open",
    ),
    "P7-08": (
        "Task-aware scoped E5, source catalogue and retained rank-before-cap passages",
        "Same-checkpoint production hybrid ranking in former validation",
    ),
}


def main():
    prior = json.loads((HERE.parent / "phase7i/acceptance.json").read_bytes())
    results = json.loads((HERE / "results.json").read_bytes())
    current = results["components"].get("task_aware", {})
    validation = current.get("validation", {})
    assertions = validation.get("assertions", {})
    metrics = {
        "P7-08": validation.get("hybrid_hit5"),
        "P7-13": {
            "supporting_source": assertions.get("supporting_source"),
            "literal_claim": assertions.get("claim"),
        },
        "P7-17": current.get("overall", {}).get("strict"),
        "P7-19": assertions.get("numeric"),
        "P7-21": results["models"],
        "P7-22": {
            k: (results.get("planner") or {}).get(k)
            for k in ("baseline", "semantic_top1", "validated", "denominator")
        },
        "P7-23": assertions.get("parameters"),
        "P7-24": {k: v["strict"] for k, v in current.get("forms", {}).items()},
        "P7-25": assertions.get("language"),
        "P7-46": results["protected"],
    }
    for row in prior["criteria"]:
        implementation, evidence = OVERRIDES.get(
            row["id"],
            ("Existing verified capability retained", "Retained Phase 7 acceptance evidence"),
        )
        row["phase7j"] = {
            "implementation": implementation,
            "verification": evidence,
            "measured": metrics.get(row["id"]),
            "checkpoint_artifact": "results.json"
            if row["id"] in OVERRIDES or row["id"] == "P7-46"
            else "../phase7i/acceptance.json",
            "remaining_dependency": row["limitation"],
            "status": row["current"],
        }
    prior["score"] = dict(Counter(row["current"] for row in prior["criteria"]))
    prior["note"] = (
        "Original scope retained. Exposed comparator results and proposed rubric diagnostics do not supply independent acceptance credit."
    )
    (HERE / "acceptance.json").write_text(
        json.dumps(prior, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )


if __name__ == "__main__":
    main()

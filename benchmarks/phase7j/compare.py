"""Publish aggregate and per-case comparisons without archived text or raw questions."""

import json
from collections import Counter
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
DATA = ROOT / "data/reports"
MODES = ("baseline", "task_aware")


def load(path):
    return json.loads(path.read_bytes()) if path.is_file() else None


def report(name):
    return load(DATA / f"phase7j-{name}.json")


def component_summary(rows):
    grades = {}
    for key in sorted({k for row in rows for k in row["checks"]}):
        applicable = [row["checks"][key] for row in rows if row["checks"].get(key) is not None]
        grades[key] = [sum(value is True for value in applicable), len(applicable)]
    document = [r for r in rows if "production_rank" in r]
    return {
        "strict": [sum(r["passed"] for r in rows), len(rows)],
        "assertions": grades,
        "hybrid_hit5": [sum(0 < r["production_rank"] <= 5 for r in document), len(document)],
        "diagnostic_top30": [
            sum(0 < r["diagnostic_top30_rank"] <= 30 for r in document),
            len(document),
        ],
        "unavailable": [r["id"] for r in rows if r.get("status") == "service_unavailable"],
    }


def model_summary(data):
    if data is None:
        return None
    rows = data["rows"]
    return {
        **{k: v for k, v in data.items() if k != "rows"},
        "sample_size": len(rows),
        "strict_automated": sum(r["strict_automated_screen"] for r in rows),
        "factual_markers": sum(r["factual_markers"] for r in rows),
        "schema": sum(r["schema"] for r in rows),
        "id_match": sum(r["evidence_id_correct"] for r in rows),
        "script": sum(r["script_matches"] for r in rows),
        "errors": dict(Counter(r["error"] for r in rows if r["error"])),
        "median_ms": median(r["duration_ms"] for r in rows) if rows else None,
        "max_ms": max((r["duration_ms"] for r in rows), default=None),
        "manual_review": "pending",
    }


def proposed_diagnostic(proposal, rows):
    actual = {r["id"]: r for r in rows}
    output = []
    for case in proposal["cases"]:
        if (row := actual.get(case["id"])) is None:
            continue
        task = case["task"]
        checks = row["checks"]
        score = None
        if task == "locator":
            score = all(
                checks.get(key)
                for key in ("supporting_source", "citation_references", "source_boundary")
            )
        elif task == "restricted":
            score = (
                row.get("status") == "out_of_scope"
                and not row["answer"]["citations"]
                and not row["answer"]["blocks"]
            )
        output.append(
            {
                "id": case["id"],
                "task": task,
                "original_strict": row["passed"],
                "proposal_diagnostic": score,
                "review_approved": False,
            }
        )
    return output


def main():
    states = {mode: report(f"components-{mode}") for mode in MODES}
    dataset = load(DATA / "phase7h-component-scenarios.json")
    source_cases = {r["id"]: r for r in dataset}
    by_mode = {
        mode: {r["id"]: r for r in state["results"]} for mode, state in states.items() if state
    }
    proposal = load(HERE / "rubric-proposal.json")
    summary = {
        "components": {},
        "models": {mode: model_summary(report(f"model-{mode}")) for mode in ("baseline", "4b")},
        "hosted": report("hosted-status") or {"executed": bool(report("hosted-reference"))},
        "protected": {mode: report(f"protected-{mode}") for mode in MODES},
        "fresh_gates": {
            "locked_70": "gated",
            "historical_1050": "gated",
            "independent_350": "gated",
        },
    }
    planner = report("planner-screen")
    summary["planner"] = planner
    for mode in ("baseline", "task-aware"):
        exposed = report(f"exposed-{mode}")
        summary[f"exposed_{mode.replace('-', '_')}"] = (
            {"pending": exposed["pending"], "result": exposed.get("result")} if exposed else None
        )
    isolated = report("parallel-control-54")
    summary["parallel_passage_patch_control"] = (
        {
            "pending": isolated["pending"],
            "metrics": component_summary(isolated["results"]),
            "sql_error_classes": isolated.get("sql_error_classes"),
        }
        if isolated
        else None
    )
    summary["quiet_recheck"] = report("quiet-recheck")
    summary["path_timing"] = report("path-timing")
    summary["catalogue_transition"] = report("catalogue-transition")
    summary["focused_baseline"] = {
        gate: (report(f"focused-{gate}") or {}).get("result") for gate in "BCDE"
    }
    focused = {
        row["id"]: row
        for gate in "BCDE"
        for row in (report(f"focused-{gate}") or {}).get("rows", [])
    }
    summary["focused_unique"] = {
        "strict": [sum(r["confirmation"]["passed"] for r in focused.values()), len(focused)],
        "failures": [r["id"] for r in focused.values() if not r["confirmation"]["passed"]],
        "by_kind": {
            kind: [
                sum(r["confirmation"]["passed"] for r in focused.values() if r["kind"] == kind),
                sum(r["kind"] == kind for r in focused.values()),
            ]
            for kind in sorted({r["kind"] for r in focused.values()})
        },
    }

    for mode, rows in by_mode.items():
        all_rows = list(rows.values())
        summary["components"][mode] = {
            "dataset_sha256": states[mode]["dataset_sha256"],
            "pending": states[mode]["pending"],
            "overall": component_summary(all_rows),
            "validation": component_summary(
                [r for r in all_rows if r["partition"] == "validation"]
            ),
            "forms": {
                form: component_summary(
                    [r for r in all_rows if r["form"] == form and r["partition"] == "validation"]
                )
                for form in sorted({r["form"] for r in all_rows})
            },
            "rubric_proposals_diagnostic": proposed_diagnostic(proposal, all_rows),
        }
    left, right = (by_mode.get(mode, {}) for mode in MODES)
    summary["paired_cases"] = [
        {
            "id": case_id,
            "category": source_cases[case_id]["category"],
            "form": right[case_id]["form"],
            "baseline_passed": left[case_id]["passed"],
            "task_aware_passed": right[case_id]["passed"],
            "deltas": {
                key: [previous, right[case_id]["checks"].get(key)]
                for key, previous in left[case_id]["checks"].items()
                if previous != right[case_id]["checks"].get(key)
            },
        }
        for case_id in sorted(left.keys() & right.keys())
    ]
    inherited = load(ROOT / "benchmarks/phase7i/results.json")
    validation = list(right.values())
    summary["coverage"] = [
        {
            **row,
            "task_aware_exposed_passes": sum(
                q["passed"]
                for q in validation
                if source_cases[q["id"]]["category"] == row["category"]
            ),
            "task_aware_exposed_cases": sum(
                source_cases[q["id"]]["category"] == row["category"] for q in validation
            ),
            "independent_factual_answerability": "unverified",
        }
        for row in inherited["coverage"]["matrix"]
    ]
    (HERE / "results.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n"
    )


if __name__ == "__main__":
    main()

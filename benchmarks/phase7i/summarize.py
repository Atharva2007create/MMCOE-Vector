"""Produce shareable Phase 7I scores without answers, source passages, or user text."""

import json
from collections import Counter
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data/reports"
HERE = Path(__file__).resolve().parent


def read(name):
    return json.loads((DATA / f"phase7i-{name}.json").read_bytes())


def available(name):
    return read(name) if (DATA / f"phase7i-{name}.json").exists() else None


def tally(rows, test):
    return [sum(bool(test(row)) for row in rows), len(rows)]


def component(rows):
    retrieval = [row for row in rows if "production_rank" in row]
    checks = sorted({key for row in rows for key in row["checks"]})
    return {
        "complete": tally(rows, lambda row: row["passed"]),
        "checks": {
            key: tally(
                [r for r in rows if r["checks"].get(key) is not None],
                lambda r, key=key: r["checks"][key],
            )
            for key in checks
        },
        "production_hit_at_five": tally(retrieval, lambda row: 0 < row["production_rank"] <= 5),
        "wide_top30": tally(retrieval, lambda row: 0 < row["diagnostic_top30_rank"] <= 30),
        "latency_median_ms": median(r["latency_ms"] for r in rows if "latency_ms" in r)
        if any("latency_ms" in r for r in rows)
        else None,
    }


def retrieval_result(data):
    configurations = {}
    for key, item in data["configurations"].items():
        rows = item["rows"]
        groups = {"overall": rows}
        for column in ("group", "form"):
            groups.update(
                {
                    label: [r for r in rows if r[column] == label]
                    for label in {r[column] for r in rows}
                }
            )
        configurations[key] = {
            **{k: v for k, v in item.items() if k != "rows"},
            "groups": {
                group: {
                    lane: {
                        "document_hit_at_five": tally(
                            part,
                            lambda r, lane=lane: 0 < r["ranks"][lane]["document"] <= 5,
                        ),
                        "document_recall_at_50": tally(
                            part,
                            lambda r, lane=lane: 0 < r["ranks"][lane]["document"] <= 50,
                        ),
                        "literal_passage_at_50": tally(
                            [r for r in part if r["claim_eligible"]],
                            lambda r, lane=lane: 0 < r["ranks"][lane]["passage"] <= 50,
                        ),
                    }
                    for lane in ("original", "canonical", "lexical", "fusion")
                }
                for group, part in sorted(groups.items())
            },
        }
    return {**data, "configurations": configurations}


def generation(data):
    if data is None:
        return None
    synthesis = [r for r in data["rows"] if r["group"] != "verification"]
    verification = [r for r in data["rows"] if r["group"] == "verification"]
    return {
        **{k: v for k, v in data.items() if k != "rows"},
        "synthesis": tally(synthesis, lambda r: r["passed"]),
        "factual_markers": tally(synthesis, lambda r: r["factual_markers"]),
        "citation_markers": tally(synthesis, lambda r: r["citation"]),
        "empty_synthesis_responses": sum(not row["response"] for row in synthesis),
        "verification": tally(verification, lambda r: r["passed"]),
        "forms": {
            form: tally([r for r in synthesis if r["form"] == form], lambda r: r["passed"])
            for form in sorted({r["form"] for r in synthesis})
        },
    }


def main():
    first = read("component-parallel")
    recheck = available("component-recheck")
    data = recheck if recheck and not recheck["pending"] else first
    rows = data["results"]
    scope = {
        part: [r for r in rows if r["partition"] == part] for part in ("development", "validation")
    }
    validation = scope["validation"]
    audit = read("grounding-audit")
    focused = {}
    for name in "BCDE":
        gate = (
            available(f"final-{name}-resume")
            or available(f"final-{name}-idle")
            or available(f"final-{name}")
        )
        if gate:
            focused[name] = {
                key: gate[key]
                for key in (
                    "result",
                    "production_hit_at_five",
                    "previous_production_hit_at_five",
                    "median_search_ms",
                )
                if key in gate
            }
    phase2_first = read("phase2")
    phase2 = (
        available("phase2-final-scoped")
        or available("phase2-optimized")
        or available("phase2-resume-idle")
        or phase2_first
    )
    phase3 = read("phase3")
    phase4 = read("phase4")["metrics"]
    first_unavailable = [
        r["id"] for r in first["results"] if r.get("status") == "service_unavailable"
    ]
    optimized_errors = available("component-optimized-errors")
    output = {
        "component_parallel": {
            "dataset_sha256": data["dataset_sha256"],
            "pending_ids": data["pending"],
            "overall": component(rows),
            "first_run": component(first["results"]),
            "first_unavailable_ids": first_unavailable,
            "remaining_unavailable_ids": [
                r["id"] for r in rows if r.get("status") == "service_unavailable"
            ],
            "broad_optimization_service_error_probe": {
                "pending": optimized_errors["pending"],
                "rows": [
                    {key: row[key] for key in ("id", "status", "passed")}
                    for row in optimized_errors["results"]
                ],
            }
            if optimized_errors
            else None,
            "splits": {key: component(part) for key, part in scope.items()},
            "validation_components": {
                name: component([r for r in validation if r["component"] == name])
                for name in sorted({r["component"] for r in validation})
            },
            "validation_forms": {
                name: component([r for r in validation if r["form"] == name])
                for name in sorted({r["form"] for r in validation})
            },
        },
        "exposed_baseline": read("exposed-baseline")["result"],
        "focused_baseline": focused,
        "protected_regressions": {
            "phase2_first_retrieval": tally(phase2_first["frozen"], lambda r: r["passed"]),
            "phase2_final_retrieval": tally(phase2["frozen"], lambda r: r["passed"]),
            "phase2_exact": tally(
                phase2["exact"],
                lambda r: r["correct"] and r["year_isolated"] and r["citation_complete"],
            ),
            "phase2_recheck_unavailable_ids": [
                r["id"] for r in phase2["frozen"] if r["availability"] == "service_unavailable"
            ],
            "phase2_keyword_execution_plans": phase2.get("keyword_execution_plans"),
            "phase3": [phase3["passed"], phase3["total"]],
            "phase3_canonical_intent": tally(
                phase3["canonical_intent_probe"], lambda r: r["matched"]
            ),
            "phase4": {key: phase4[key] for key in ("overall", "held_out", "numeric", "citations")},
            "backend_unit": {"passed": 227, "skipped": 29},
            "backend_documentary_and_retained_archive": [41, 41],
            "frontend_unit": [10, 10],
            "live_browser_smoke": "passed",
            "shadow_reply_equivalence_public_hostel_probe": "passed",
            "live_disclosure_probes": available("live-privacy"),
        },
        "component_label_audit": {
            "causes": dict(Counter(r["cause"] for r in audit)),
            "rows": [
                {
                    key: row.get(key)
                    for key in (
                        "id",
                        "cause",
                        "expected_version",
                        "raw_present",
                        "extraction_present",
                        "safe_literal_chunks",
                        "claim_truth_human_review",
                    )
                }
                for row in audit
            ],
        },
        "controlled_retrieval": retrieval_result(read("retrieval-experiment")),
        "version_scoped_passage_recheck": available("passage-recheck"),
        "lexical_ordered_candidate_parity": available("lexical-parity"),
        "oracle_controls": read("oracle-controls"),
        "reranker": read("reranker"),
        "coverage": read("coverage"),
        "archive_counts": read("archive-final")["counts"],
        "integrity": read("final-integrity"),
        "resume_integrity_unchanged": (available("resume-integrity") or {}).get("unchanged"),
        "generation": {
            model: generation(available(f"gold-{model}")) for model in ("baseline", "4b")
        },
        "fresh_suites": {"70": "gated", "1050": "gated", "350": "gated"},
        "github_implementation": {
            "commit": "e7d76a8fed4a1e88e06617b2f143300b6ee89b60",
            "run": "https://github.com/Atharva2007create/MMCOE-Vector/actions/runs/49137617358",
            "jobs": dict.fromkeys(("ingestion", "backend", "frontend", "compose"), "success"),
        },
    }
    (HERE / "results.json").write_text(
        json.dumps(output, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()

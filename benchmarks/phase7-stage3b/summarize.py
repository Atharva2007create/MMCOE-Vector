"""Assemble observed Stage 3B results from resumable local checkpoints."""

import json
from collections import Counter
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
CHECKPOINT = HERE / "checkpoints"


def main():
    stages = {}
    measurements = {}
    checkpoint_hashes = {}
    for name in (
        "passage-loss",
        "opening-integrity",
        "confirmation-lock",
        "metadata-pruning-probe",
        "final-verification",
        "final-backend-integrity",
        "closing-integrity",
        "metadata-parity",
        "reliability-control-opening",
        "reliability-control-metadata-batches",
        "reliability",
        "reliability-control-metadata-batches-second",
        "protected-targeted",
        "targeted-regressions",
        "interpretation-pilot",
        "passages-pilot",
        "combined-pilot",
        "combined_dense-pilot",
        "combined-development",
        "hybrid-development",
        "catalogue-fallback-development",
        "combined-boundary",
        "catalogue-boundary",
        "confirmation-result",
    ):
        path = CHECKPOINT / (name + ".json")
        if not path.exists():
            continue
        raw = path.read_bytes()
        checkpoint_hashes[name] = sha256(raw).hexdigest()
        result = json.loads(raw)
        if name.startswith("reliability"):
            stages[name] = {
                "pending": result["pending"],
                "runs": {
                    key: {
                        **value["metrics"],
                        "pool_peak": value["pool_peak"],
                        "pool_after": value["pool_after"],
                        "signature_differences": value["signature_differences"],
                    }
                    for key, value in result["runs"].items()
                },
            }
        elif isinstance(result, dict) and "metrics" in result:
            stages[name] = {"metrics": result["metrics"], "pending": result["pending"]}
            measurements[name] = result["rows"]
        else:
            if name == "final-backend-integrity":
                result["knowledge"].pop("qwen_sha256", None)
            stages[name] = result
    prepared = (HERE / "confirmation.json").read_bytes()
    fixture = json.loads(prepared)
    result = {
        "starting_commit": "8f6fb23460f2f891ca1df697a4edc947fee06459",
        "api_cost_usd": 0,
        "fixture": {
            "sha256": sha256(prepared).hexdigest(),
            "cases": len(fixture["cases"]),
            "families": len({r["family"] for r in fixture["cases"]}),
            "by_authority": dict(Counter(r["authority"] for r in fixture["cases"])),
            "by_form": dict(Counter(r["form"] for r in fixture["cases"])),
            "first_attempt_recorded": "confirmation-result" in measurements,
        },
        "stages": stages,
        "local_checkpoint_sha256": checkpoint_hashes,
    }
    confirmation = measurements.get("confirmation-result", [])
    result["confirmation_breakdown"] = {
        field: {
            key: {
                "cases": len(group),
                "doc30": sum(0 < row["document_rank"] <= 30 for row in group),
                "doc5": sum(0 < row["document_rank"] <= 5 for row in group),
                "passage24": sum(0 < row["passage_rank"] <= 24 for row in group),
                "passage5": sum(0 < row["passage_rank"] <= 5 for row in group),
            }
            for key in sorted({row[field] for row in confirmation})
            if (group := [row for row in confirmation if row[field] == key])
        }
        for field in ("form", "authority")
    }
    parts = [json.dumps(result, ensure_ascii=False, indent=2).removesuffix("\n}")]
    for name, rows in measurements.items():
        lines = ",\n".join(
            "      " + json.dumps(row, separators=(",", ":"), ensure_ascii=False)
            for row in rows
        )
        if name == next(iter(measurements)):
            parts.append(',\n  "case_results": {')
        else:
            parts.append(",")
        parts.append(f'\n    "{name}": [\n{lines}\n    ]')
    if measurements:
        parts.append("\n  }")
    output = "".join(parts) + "\n}\n"
    json.loads(output)
    (HERE / "results.json").write_text(output, encoding="utf8")


if __name__ == "__main__":
    main()

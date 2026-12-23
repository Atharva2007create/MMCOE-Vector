"""Aggregate local measurements. Keep raw pools, translations and weights outside Git."""

from collections import Counter
from statistics import median

from app.ingestion.__main__ import save
from local_archive import DEST
from pilot import HERE
from scope_replay import metrics
from scorecard import load


def recorded(f):
    return load(DEST / "selection" / (f + ".json"))


def numbers(rows):
    labels = [q["checks"]["numeric"] for q in rows if q["checks"].get("numeric") is not None]
    return [sum(labels), len(labels)]


def protected():
    report = recorded("protected")
    focused = recorded("focused136")
    numeric = recorded("numeric")
    if (
        focused["pending"]
        or numeric["pending"]
        or not report["run_id"] == focused["run_id"] == numeric["run_id"]
    ):
        raise ValueError("Unmatched regressions")
    assert report["integrity"]["tables_match"]
    rows = focused["rows"]
    report["focused"] = {
        "overall": [sum(q["passed"] for q in rows), len(rows)],
        "numeric": numbers(rows),
        "failures": {q["id"]: q["failures"] for q in rows if not q["passed"]},
    }
    report["component_numeric"] = {
        "score": numbers(numeric["results"]),
        "dataset": numeric["dataset_sha256"],
    }
    actual = report.pop("integrity")["current"]
    stamp = load(HERE / "selector-results.json")["snapshot"]
    assert actual["tables"] == stamp["tables"] and actual["embedding_model"] == stamp["model"]
    report["database"] = actual["db"]
    return report


def analysis(result):
    old = load(HERE / "integrated-results.json")
    stored = {s["id"]: s for s in recorded("pool")["rows"]}
    original = old["confirmation"]["rows"]
    summary = {}
    for prior, current in zip(original, result["last"]["rows"], strict=True):
        assert prior["id"] == current["id"]
        rank = prior["passage_rank"]
        if 0 < rank <= 5:
            continue
        q = prior["id"]
        case = stored[q]
        assert prior["pool_rank"] == (min(case["hits"]) + 1 if case["hits"] else 0)
        if not case["hits"]:
            cause = "candidate absent"
        elif not rank:
            assert prior["pool_rank"] > 24
            cause = "rank before truncation"
        else:
            cause = "below fifth"
        summary[q] = {
            "loss": cause,
            "old_pool": prior["pool_rank"],
            "old_package": rank,
            "new_pool": current["pool_rank"],
            "new_package": current["passage_rank"],
        }
    return summary


def translation(result):
    oracle = recorded("oracle")
    translated = recorded("comparison")["translated"]
    old = load(HERE / "integrated-results.json")
    output = {}
    for name, ref, group in [
        ("last", "confirmation", oracle[:20]),
        ("pilot", "pilot", oracle[20:]),
    ]:
        ids = {r["id"] for r in group}
        output[name] = {}
        for key, arr in [
            ("baseline", old[ref]["rows"]),
            ("english_oracle", group),
            ("machine_view_with_guard", translated),
            ("joint_pipeline", result[name]["rows"]),
        ]:
            rows = [r for r in arr if r["id"] in ids]
            assert len(rows) == len(group)
            output[name][key] = metrics(rows)
    raw = recorded("native")
    output["local_screen"] = {
        "count": len(raw),
        "preliminary_validation_fallbacks": [
            k for k, v in raw.items() if not v["verified_entities"]
        ],
        "median_ms": median(r["ms"] for r in raw.values()),
        "recorded_peak_bytes": 390578176,
    }
    return output


def build():
    result = load(HERE / "selection-results.json")
    frozen = load(HERE / "selection-freeze.json")
    assert result["code"] == frozen["candidate"]
    study = {
        "candidate": result["code"],
        "regressions": protected(),
        "development_losses": analysis(result),
        "native": translation(result),
    }
    study["conditioned_panels"] = {
        name: {**recorded(name + "-screen"), "compact": recorded(name + "-compact")}
        for name in ["bge", "l2"]
    }
    study["ablation"] = {
        k: {a: m["total"] for a, m in recorded(k)["metrics"].items()}
        for k in ["comparison", "lanes"]
    }
    if "fresh" in result:
        questions = load(HERE / "selection-confirmation.json")["cases"]
        eligible = {
            q["id"]
            for q in questions
            if q["expect"]["evidence"][0]["version_id"] not in frozen["overlap_versions"]
        }
        rows = result["fresh"]["rows"]
        assert len(rows) == 70 and len(eligible) == 66
        study["disjoint_version_subset"] = metrics([q for q in rows if q["id"] in eligible])
        study["review_cases"] = [q["id"] for q in rows if q["trace"]["review_flags"]]
        study["pairs_at_five"] = dict(
            Counter(
                sum(0 < q["passage_rank"] <= 5 for q in rows[n : n + 2]) for n in range(0, 70, 2)
            )
        )
    save(HERE / "selection-review.json", study)


if __name__ == "__main__":
    build()

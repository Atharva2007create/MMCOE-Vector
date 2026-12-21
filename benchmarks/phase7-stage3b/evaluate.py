"""Score fixed document and passage units for the staged Stage 3B experiments."""

import argparse
import json
import sys
from collections import Counter
from hashlib import sha256
from pathlib import Path
from statistics import median, quantiles
from time import monotonic, process_time

from app.chat.phase7_evaluate import fold
from app.ingestion.__main__ import save
from app.knowledge.__main__ import connect
from app.knowledge.disclosure import restricted_passage
from app.knowledge.document_evidence_stage3b import PROFILES, retrieve_stage3b
from app.knowledge.evaluate import QueryVectors
from app.knowledge.retrieval import SearchFilters, SearchRequest

ROOT = Path(__file__).resolve().parents[2]
HERE = ROOT / "benchmarks/phase7-stage3b"
CHECKPOINT = HERE / "checkpoints"
sys.path.insert(0, str(ROOT / "benchmarks/phase7-stage3"))
from audit import first_rank, frozen, url_key


def development(pilot):
    cases = frozen()
    existing = json.loads(
        (ROOT / "benchmarks/phase7-stage3/confirmation.json").read_bytes()
    )["cases"]
    native = [
        {**case, "component": "old_native"}
        for case in existing
        if case["form"].startswith("native-")
    ]
    forms = sorted({c["form"] for c in cases})
    if pilot:
        cases = [
            c
            for kind in ("documents", "grounding")
            for form in forms
            for c in [r for r in cases if r["form"] == form and r["component"] == kind][
                : 2 if kind == "documents" else 4
            ]
        ]
    return cases + native


def evaluate(engine, case, profile, encoder):
    expected = case["expect"]
    evidence = expected.get("evidence", [])
    labels = {
        row["version_id"]: fold(row.get("passage", expected.get("claim", "")))
        for row in evidence
    }
    urls = {url_key(row["url"]) for row in evidence}
    filters = case.get(
        "filters", expected.get("filters", {"topic": expected.get("retrieval_topic")})
    )
    request = SearchRequest(query=case["query"][:320], filters=SearchFilters(**filters))
    started, cpu = monotonic(), process_time()
    package = retrieve_stage3b(engine, request, profile=profile, encoder=encoder)
    latency = round((monotonic() - started) * 1000, 2)
    cpu_ms = round((process_time() - cpu) * 1000, 2)

    def supports(candidate):
        passage = candidate.evidence
        marker = labels.get(passage.source.version)
        return bool(marker and marker in fold(passage.quote))

    return {
        "id": case["id"],
        "component": case["component"],
        "form": case["form"],
        "authority": case.get("authority"),
        "status": package.availability,
        "expected_status": expected.get("availability"),
        "latency_ms": latency,
        "client_cpu_ms": cpu_ms,
        "document_rank": first_rank(package.documents, lambda doc: doc.id in labels),
        "url_rank": first_rank(package.documents, lambda doc: url_key(doc.url) in urls),
        "passage_rank": first_rank(package.results, supports),
        "document_count": len(package.documents),
        "passage_count": len(package.results),
        "privacy_failure": any(
            restricted_passage(p.evidence.quote, p.evidence.source.url)
            for p in package.results
        ),
    }


def summary(rows):
    times = [r["latency_ms"] for r in rows]
    return {
        "count": len(rows),
        "document": {
            k: sum(0 < r["document_rank"] <= k for r in rows) for k in (1, 3, 5, 10, 30)
        },
        "passage": {
            k: sum(0 < r["passage_rank"] <= k for r in rows) for k in (1, 5, 24)
        },
        "statuses": dict(Counter(r["status"] for r in rows)),
        "matched_controls": sum(
            r["expected_status"] == r["status"] and not r["privacy_failure"]
            for r in rows
        ),
        "latency_ms": {
            "median": round(median(times), 2),
            "p95": round(quantiles(times, n=20, method="inclusive")[-1], 2)
            if len(times) > 1
            else times[0],
        },
        "median_client_cpu_ms": round(median(r["client_cpu_ms"] for r in rows), 2),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", choices=PROFILES)
    parser.add_argument("output", type=Path)
    parser.add_argument("--fixture", type=Path)
    parser.add_argument("--pilot", action="store_true")
    parser.add_argument(
        "--group", choices=("documents", "grounding", "old_native"), action="append"
    )
    args = parser.parse_args()
    if args.fixture:
        cases = json.loads(args.fixture.read_bytes())["cases"]
    else:
        cases = development(args.pilot)
    if args.group:
        cases = [case for case in cases if case["component"] in args.group]
    identity = sha256(json.dumps(cases, sort_keys=True).encode()).hexdigest()
    if args.output.exists():
        data = json.loads(args.output.read_bytes())
        if data["configuration"] != args.profile or data["fixture"] != identity:
            raise ValueError(
                "Experiment checkpoint differs from requested configuration or cases"
            )
    else:
        data = {
            "configuration": args.profile,
            "fixture": identity,
            "pending": [c["id"] for c in cases],
            "rows": [],
        }
    engine = connect()
    try:
        encoder = (
            QueryVectors() if args.profile in {"combined_dense", "hybrid"} else None
        )
        for case in cases:
            if case["id"] not in data["pending"]:
                continue
            data["rows"].append(evaluate(engine, case, args.profile, encoder))
            data["pending"].remove(case["id"])
            save(args.output, data)
            if len(data["rows"]) % 20 == 0:
                print(args.profile, len(data["rows"]), flush=True)
        data["metrics"] = {
            key: summary([row for row in data["rows"] if row["component"] == key])
            for key in sorted({r["component"] for r in data["rows"]})
        }
        save(args.output, data)
        print(json.dumps(data["metrics"]), flush=True)
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()

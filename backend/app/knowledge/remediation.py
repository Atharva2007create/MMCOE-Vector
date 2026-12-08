"""Run development comparisons or the frozen Phase 2 remediation assessment."""

import argparse
import json
from time import perf_counter

from app.ingestion.__main__ import CONFIG, DATA, read_json, save

from .__main__ import connect
from .evaluate import QueryVectors, cases, evaluate_structured, measure_mode
from .retrieval import KnowledgeService, SearchFilters, SearchRequest

EMPTY = {"no_match", "year_unavailable", "confirmation_required"}


def evaluate_validation(service, entries):
    results = []
    for row in entries:
        params = SearchFilters(**row["filters"])
        result = service.search(
            SearchRequest(query=row["query"], mode=row.get("mode", "hybrid"), filters=params)
        )
        if row.get("missing"):
            passed = not result.results and result.availability in EMPTY
        elif "amount" in row:
            passed = bool(result.results) and all(
                item.record["amount"] == row["amount"]
                and item.academic_year == params.academic_year
                and (params.route is None or item.route == params.route)
                for item in result.results
            )
        else:
            passed = any(
                row["url"] in citation.url for item in result.results for citation in item.citations
            )
        results.append(
            {
                "id": row["id"],
                "passed": passed,
                "availability": result.availability,
                "language": row["language"],
            }
        )
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--final", action="store_true")
    parser.add_argument(
        "--checkpoint", default="current", choices=("one", "two", "three", "current")
    )
    args = parser.parse_args()
    entries = list(cases())
    if not args.final:
        entries = [row for row in entries if row["split"] == "development"]
    engine = connect()
    try:
        encoder = QueryVectors()
        service = KnowledgeService(engine, encoder)
        started = perf_counter()
        encoder.warm([row["query"] for row in entries])
        report = {"query_embedding_batch_ms": round((perf_counter() - started) * 1000, 1)}
        report["hybrid"] = measure_mode(service, entries, "hybrid", 5, rerank=True)
        if args.final:
            validation = read_json(CONFIG / "retrieval-validation.json")["cases"]
            report["validation"] = evaluate_validation(service, validation)
            report["structured"] = evaluate_structured(service)
            future = []
            for row in entries:
                if row["category"] not in {"Q06", "Q14"}:
                    continue
                for mode in ("keyword", "semantic", "hybrid"):
                    response = service.search(
                        SearchRequest(
                            query=row["query"],
                            mode=mode,
                            filters=SearchFilters(topic="admission", academic_year="2027-28"),
                        )
                    )
                    future.append(
                        {
                            "id": row["id"],
                            "mode": mode,
                            "passed": response.availability == "year_unavailable"
                            and not response.results,
                        }
                    )
            report["future_cap"] = future
        stage = "final" if args.final else args.checkpoint
        save(DATA / "reports" / f"phase2-remediation-{stage}.json", report)
        print(json.dumps(report, ensure_ascii=False))
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()

"""Run development comparisons or the frozen Phase 2 remediation assessment."""

import argparse
import csv
import json
from hashlib import sha256
from time import perf_counter

from sqlalchemy import text

from app.ingestion.__main__ import CONFIG, DATA, read_json, save

from .__main__ import connect
from .evaluate import QueryVectors, cases, evaluate_structured, measure_mode
from .retrieval import KnowledgeService, SearchFilters, SearchRequest

EMPTY = {"no_match", "year_unavailable", "confirmation_required"}
FINAL_SET = CONFIG / "retrieval-validation-final.tsv"


def frozen_cases():
    with FINAL_SET.open(encoding="utf-8") as stream:
        rows = csv.reader(
            (line for line in stream if line.strip() and not line.startswith("#")), delimiter="\t"
        )
        return [
            {
                "id": identifier,
                "language": language,
                "filters": {"topic": topic},
                "query": query,
                "urls": targets.split("|"),
            }
            for identifier, language, topic, query, targets in rows
        ]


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
            targets = row["urls"] if "urls" in row else [row["url"]]
            rank = next(
                (
                    index
                    for index, item in enumerate(result.results, 1)
                    if any(
                        target in citation.url for citation in item.citations for target in targets
                    )
                ),
                None,
            )
            passed = rank is not None
        results.append(
            {
                "id": row["id"],
                "passed": passed,
                "availability": result.availability,
                "language": row["language"],
            }
        )
        if "urls" in row or "url" in row:
            results[-1].update(
                rank=rank,
                top_urls=[citation.url for item in result.results for citation in item.citations],
                valid_citations=all(
                    citation.active
                    and citation.url.startswith("https://")
                    and citation.version
                    and citation.artifact
                    for item in result.results
                    for citation in item.citations
                ),
            )
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--final", action="store_true")
    parser.add_argument(
        "--closure",
        action="store_true",
        help="Assess the new frozen validation set and all original regressions",
    )
    parser.add_argument(
        "--checkpoint", default="current", choices=("one", "two", "three", "current")
    )
    args = parser.parse_args()
    args.final = args.final or args.closure
    entries = list(cases())
    if not args.final:
        entries = [row for row in entries if row["split"] == "development"]
    engine = connect()
    try:
        frozen = frozen_cases() if args.closure else []
        if frozen:
            with engine.connect() as connection:
                indexed = list(
                    connection.scalars(
                        text("""SELECT DISTINCT r.url FROM kb_evidence e
                    JOIN kb_version v ON v.id=e.version_id JOIN kb_resource r ON r.id=v.resource_id
                    WHERE e.active AND v.active AND e.chunk_id IS NOT NULL""")
                    )
                )
            if len(frozen) != 30 or any(
                not any(target in url for url in indexed)
                for row in frozen
                for target in row["urls"]
            ):
                raise ValueError(
                    "frozen evaluation requires 30 cases with archived active evidence"
                )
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
        if args.closure:
            report["frozen_label_sha256"] = sha256(FINAL_SET.read_bytes()).hexdigest()
            report["frozen_validation"] = evaluate_validation(service, frozen)
        stage = "closure" if args.closure else "final" if args.final else args.checkpoint
        save(DATA / "reports" / f"phase2-remediation-{stage}.json", report)
        print(json.dumps(report, ensure_ascii=False))
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()

"""Grounded retrieval evaluation against the live local PostgreSQL knowledge base."""

import csv
import re
from collections import Counter, defaultdict
from statistics import median
from time import perf_counter

from app.ingestion.__main__ import CONFIG

from .embeddings import LocalEncoder
from .retrieval import TOPIC_FAMILY, KnowledgeService, SearchFilters, SearchRequest

EXACT = (
    (
        {
            "fact_kind": "approved_fee",
            "programme": "B.Tech",
            "academic_year": "2026-27",
            "fee_type": "approved_total",
        },
        "135500",
    ),
    (
        {
            "fact_kind": "approved_fee",
            "programme": "M.Tech",
            "academic_year": "2026-27",
            "fee_type": "approved_total",
        },
        "90000",
    ),
    (
        {
            "fact_kind": "approved_fee",
            "programme": "MBA",
            "academic_year": "2026-27",
            "fee_type": "approved_total",
        },
        "41500",
    ),
    (
        {
            "fact_kind": "approved_fee",
            "programme": "B.Tech",
            "academic_year": "2023-24",
            "fee_type": "approved_total",
        },
        "80000",
    ),
    ({"fact_kind": "hostel_fee", "academic_year": "2026-27", "fee_type": "total"}, "120000"),
    (
        {
            "fact_kind": "intake",
            "academic_year": "2024-25",
            "choice_code": "0615624511T",
            "quota": "TFWS",
        },
        "6",
    ),
    ({"fact_kind": "intake", "academic_year": "2024-25", "choice_code": "0615624510"}, "120"),
    (
        {
            "fact_kind": "cutoff",
            "academic_year": "2025-26",
            "route": "DSE CAP",
            "round": "1",
            "choice_code": "615624510",
            "seat_category": "GOPEN",
        },
        "91.90",
    ),
    (
        {
            "fact_kind": "seat_matrix",
            "academic_year": "2023-24",
            "route": "DSE CAP",
            "round": "1",
            "choice_code": "615624510",
            "seat_category": "EWS",
        },
        "2",
    ),
    (
        {
            "fact_kind": "approved_fee",
            "programme": "B.Tech",
            "academic_year": "2027-28",
            "fee_type": "approved_total",
        },
        None,
    ),
    (
        {
            "fact_kind": "approved_fee",
            "programme": "B.Tech",
            "academic_year": "2026-27",
            "route": "DSE WP",
        },
        None,
    ),
    (
        {"fact_kind": "vacancy", "academic_year": "2023-24", "route": "DSE WP ACAP", "round": "4"},
        None,
    ),
    (
        {
            "fact_kind": "cutoff",
            "academic_year": "2025-26",
            "route": "DSE CAP",
            "round": "4",
            "choice_code": "615624510",
        },
        None,
    ),
)


def cases():
    with (CONFIG / "retrieval-evaluation.tsv").open(encoding="utf-8") as stream:
        rows = csv.reader(
            (line for line in stream if line.strip() and not line.startswith("#")), delimiter="\t"
        )
        for number, (category, topic, target, *queries) in enumerate(rows):
            for variant, query in enumerate(queries):
                language = ("en", "hi", "mr")[variant]
                if variant and not re.search(r"[\u0900-\u097f]", query):
                    language += "-Latn"
                elif variant and re.search(r"\b[A-Za-z]{3,}\b", query):
                    language += "-mixed"
                yield {
                    "id": f"{category}-{variant + 1}",
                    "category": category,
                    "topic": topic,
                    "target": None if target == "-" else target,
                    "query": query,
                    "language": language,
                    "split": "development" if variant == number % 3 else "held_out",
                }


def measure(outcomes):
    eligible = [r for r in outcomes if r["answerable"]]
    empty = [r for r in outcomes if not r["answerable"]]
    return {
        "queries": len(outcomes),
        "answerable": len(eligible),
        "hit_rate": sum(bool(r["rank"]) for r in eligible) / len(eligible) if eligible else None,
        "mrr": sum(1 / r["rank"] for r in eligible if r["rank"]) / len(eligible)
        if eligible
        else None,
        "no_evidence_cases": len(empty),
        "correct_empty": sum(r["correct_empty"] for r in empty),
        "service_failures": sum(r["failed"] for r in outcomes),
        "duplicate_results": sum(r["duplicates"] for r in outcomes),
        "median_ms": round(median(r["ms"] for r in outcomes), 1),
    }


class QueryVectors:
    """Reuse actual embeddings across the semantic and hybrid benchmark passes."""

    def __init__(self):
        self.model = LocalEncoder()
        self.vectors = {}

    def warm(self, queries):
        for start in range(0, len(queries), 16):
            values = queries[start : start + 16]
            self.vectors.update(zip(values, self.model.encode(values, "query"), strict=True))

    def encode(self, values, prefix="query"):
        for value in values:
            if value not in self.vectors:
                self.vectors[value] = self.model.encode([value], prefix)[0]
        return [self.vectors[value] for value in values]


def measure_mode(service, entries, mode, limit, rerank=False):
    groups = defaultdict(list)
    for entry in entries:
        requested_year = "2027-28" if entry["category"] in {"Q06", "Q14"} else None
        request = SearchRequest(
            query=entry["query"],
            mode=mode,
            limit=limit,
            candidates=max(30, limit),
            rerank_metadata=rerank,
            filters=SearchFilters(topic=entry["topic"], academic_year=requested_year),
        )
        start = perf_counter()
        response = service.search(request)
        elapsed = (perf_counter() - start) * 1000
        rank = next(
            (
                index
                for index, result in enumerate(response.results, 1)
                if entry["target"]
                and any(entry["target"] in citation.url for citation in result.citations)
            ),
            None,
        )
        outcome = {
            "rank": rank,
            "answerable": bool(entry["target"]),
            "ms": elapsed,
            "correct_empty": not response.results
            and response.availability in {"no_match", "year_unavailable", "confirmation_required"},
            "failed": response.availability == "service_unavailable",
            "duplicates": len(response.results) - len({r.id for r in response.results}),
        }
        groups[entry["split"]].append(outcome)
        groups[entry["language"]].append(outcome)
        groups[f"{entry['split']}:{entry['language']}"].append(outcome)
    return {key: measure(rows) for key, rows in groups.items()}


def evaluate(engine, limit):
    encoder = QueryVectors()
    service = KnowledgeService(engine, encoder)
    entries = list(cases())
    start = perf_counter()
    encoder.warm([entry["query"] for entry in entries])
    embedding_ms = (perf_counter() - start) * 1000
    results = {
        mode: measure_mode(service, entries, mode, limit)
        for mode in ("keyword", "semantic", "hybrid")
    }
    development = measure_mode(
        service,
        [entry for entry in entries if entry["split"] == "development"],
        "hybrid",
        limit,
        rerank=True,
    )
    reranked_development = development["development"]
    baseline_development = results["hybrid"]["development"]
    if reranked_development["hit_rate"] > baseline_development["hit_rate"]:
        holdout = measure_mode(
            service,
            [entry for entry in entries if entry["split"] == "held_out"],
            "hybrid",
            limit,
            rerank=True,
        )
        results["hybrid_metadata"] = {
            "development": reranked_development,
            "held_out": holdout["held_out"],
        }
    return {
        "k": limit,
        "queries": len(entries),
        "languages": dict(Counter(e["language"] for e in entries)),
        "query_embedding_batch_ms": round(embedding_ms, 1),
        "rerank_development": reranked_development,
        "modes": results,
        "structured": evaluate_structured(service, limit),
    }


def evaluate_structured(service, limit=5):
    exact = []
    for values, amount in EXACT:
        filters = SearchFilters(**values)
        response = service.search(SearchRequest(mode="structured", filters=filters, limit=limit))
        correct = (
            bool(response.results)
            and all(row.record["amount"] == amount for row in response.results)
            if amount is not None
            else not response.results and response.availability != "service_unavailable"
        )
        citations = [citation for result in response.results for citation in result.citations]
        exact.append(
            {
                "filters": values,
                "expected_amount": amount,
                "correct": correct,
                "year_isolated": response.availability != "service_unavailable"
                and all(row.academic_year == filters.academic_year for row in response.results),
                "citation_complete": all(
                    c.url.startswith("https://") and c.version and c.artifact for c in citations
                ),
                "authority": all(c.source == TOPIC_FAMILY["regulated_fee"] for c in citations)
                if filters.fact_kind == "approved_fee"
                else None,
                "availability": response.availability,
            }
        )
    return exact

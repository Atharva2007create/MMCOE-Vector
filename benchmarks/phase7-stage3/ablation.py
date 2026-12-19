"""Ablate original-language E5 candidates and bounded archive neighbors on exposed cases."""

import json
from collections import Counter, defaultdict
from time import monotonic

from app.chat.phase7_evaluate import fold
from app.ingestion.__main__ import save
from app.knowledge.__main__ import connect
from app.knowledge.disclosure import restricted_passage
from app.knowledge.document_evidence import retrieve_evidence
from app.knowledge.evaluate import QueryVectors
from app.knowledge.retrieval import KnowledgeService, SearchFilters, SearchRequest
from audit import CHECKPOINT, first_rank, frozen, url_key


def main():
    base = {
        r["id"]: r
        for r in json.loads((CHECKPOINT / "candidate.json").read_bytes())["rows"]
    }
    output = CHECKPOINT / "ablation.json"
    data = json.loads(output.read_bytes()) if output.exists() else {"rows": []}
    saved = {row["id"] for row in data["rows"]}
    groups = defaultdict(list)
    for case in frozen():
        groups[case["component"], case["form"]].append(case)
    selected = [case for group in groups.values() for case in group[:4]]
    engine = connect()
    try:
        service = KnowledgeService(engine, QueryVectors())
        for case in selected:
            if case["id"] in saved:
                continue
            expected = case["expect"]
            label = expected["evidence"][0]
            marker = fold(expected.get("claim", ""))
            expected_url = url_key(label["url"])
            filters = SearchFilters(topic=expected["retrieval_topic"])
            request = SearchRequest(
                query=case["query"][:320], filters=filters, limit=30, candidates=60
            )
            started = monotonic()
            dense = service.search(request.model_copy(update={"mode": "semantic"}))
            versions = tuple(
                dict.fromkeys(
                    citation.version
                    for row in dense.results
                    for citation in row.citations
                )
            )
            candidate = retrieve_evidence(engine, request, semantic_versions=versions)
            ms = round((monotonic() - started) * 1000, 2)

            def contains(
                row, *, context=False, marker=marker, version=label["version_id"]
            ):
                passage = row.evidence
                body = passage.context() if context else passage.quote
                return (
                    marker
                    and passage.source.version == version
                    and marker in fold(body)
                    and not restricted_passage(body, passage.source.url)
                )

            data["rows"].append(
                {
                    "id": case["id"],
                    "component": case["component"],
                    "form": case["form"],
                    "before_doc_rank": base[case["id"]]["doc_rank"],
                    "before_passage_rank": base[case["id"]]["passage_rank"],
                    "fusion_doc_rank": first_rank(
                        candidate.documents,
                        lambda r, target=expected_url: url_key(r.url) == target,
                    ),
                    "fusion_passage_rank": first_rank(candidate.results, contains),
                    "fusion_neighbor_rank": first_rank(
                        candidate.results, lambda r: contains(r, context=True)
                    ),
                    "dense_status": dense.availability,
                    "package_status": candidate.availability,
                    "latency_ms": ms,
                }
            )
            save(output, data)
            if len(data["rows"]) % 14 == 0:
                print("ablation", len(data["rows"]), flush=True)
    finally:
        engine.dispose()
    print(Counter(r["package_status"] for r in data["rows"]), flush=True)


if __name__ == "__main__":
    main()

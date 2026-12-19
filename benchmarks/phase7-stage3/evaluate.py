"""Score the staged document and passage candidate on frozen archive fixtures."""

import argparse
import json
from collections import Counter
from hashlib import sha256
from pathlib import Path
from time import monotonic

from app.chat.phase7_evaluate import fold
from app.ingestion.__main__ import save
from app.knowledge.__main__ import connect
from app.knowledge.document_evidence import retrieve_evidence
from app.knowledge.retrieval import SearchFilters, SearchRequest
from audit import first_rank, frozen, url_key


def evaluate_case(engine, case):
    expected = case["expect"]
    labels = expected.get("evidence", [])
    urls = {url_key(label["url"]) for label in labels}
    versions = {label["version_id"] for label in labels}
    markers = [
        (label["version_id"], fold(label.get("passage", expected.get("claim", ""))))
        for label in labels
    ]
    markers = [(version, marker) for version, marker in markers if marker]
    start = monotonic()
    package = retrieve_evidence(
        engine,
        SearchRequest(
            query=case["query"][:320],
            mode="hybrid",
            filters=SearchFilters(
                **expected.get("filters", {"topic": expected.get("retrieval_topic")})
            ),
        ),
    )

    def exact_passage(candidate):
        passage = candidate.evidence
        for version, marker in markers:
            if passage.source.version == version and marker in fold(passage.quote):
                return True
        return False

    return {
        "id": case["id"],
        "component": case["component"],
        "form": case["form"],
        "latency_ms": round((monotonic() - start) * 1000, 2),
        "status": package.availability,
        "doc_rank": first_rank(
            package.documents, lambda item: url_key(item.url) in urls
        ),
        "version_rank": first_rank(package.documents, lambda item: item.id in versions),
        "passage_rank": first_rank(package.results, exact_passage),
        "has_passage_label": bool(markers),
        "first_url": package.documents[0].url if package.documents else None,
        "expected_status": expected.get("availability"),
        "unsafe_direct": any(r.evidence_status == "direct" for r in package.results),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkpoint", type=Path)
    parser.add_argument("--fixture", type=Path)
    parser.add_argument("--limit", type=int)
    args = parser.parse_args()
    if args.fixture:
        source = args.fixture.read_bytes()
        cases = json.loads(source)["cases"]
        fixture_id = sha256(source).hexdigest()
    else:
        cases = frozen()
        fixture_id = "exposed"
    if args.limit:
        cases = cases[: args.limit]
    checkpoint = args.checkpoint
    payload = (
        json.loads(checkpoint.read_bytes())
        if checkpoint.exists()
        else {"fixture": fixture_id, "pending": [r["id"] for r in cases], "rows": []}
    )
    if payload["fixture"] != fixture_id:
        raise ValueError("Candidate checkpoint fixture differs")
    engine = connect()
    try:
        for case in cases:
            if case["id"] not in payload["pending"]:
                continue
            payload["rows"].append(evaluate_case(engine, case))
            payload["pending"].remove(case["id"])
            save(checkpoint, payload)
            if len(payload["rows"]) % 20 == 0:
                print(len(payload["rows"]), flush=True)
        for component in sorted({row["component"] for row in payload["rows"]}):
            rows = [r for r in payload["rows"] if r["component"] == component]
            print(
                component,
                len(rows),
                Counter(r["status"] for r in rows),
                "doc 1/3/5/10/30",
                [sum(0 < r["doc_rank"] <= k for r in rows) for k in (1, 3, 5, 10, 30)],
                "passage top 5/24",
                [sum(0 < r["passage_rank"] <= k for r in rows) for k in (5, 24)],
                flush=True,
            )
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()

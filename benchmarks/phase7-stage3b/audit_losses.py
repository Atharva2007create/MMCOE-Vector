"""Trace the old candidate's parent cutoff, child segmentation and package truncation."""

import json
import sys
from collections import Counter
from pathlib import Path
from unittest.mock import patch

from app.chat.phase7_evaluate import fold
from app.ingestion.__main__ import save
from app.knowledge import document_evidence as stage3
from app.knowledge.__main__ import connect
from app.knowledge.documentary import split_passages
from app.knowledge.retrieval import SearchFilters, SearchRequest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "benchmarks/phase7-stage3"))
from audit import first_rank, frozen, oracle

CHECKPOINT = ROOT / "benchmarks/phase7-stage3b/checkpoints"


def trace(engine, case):
    label = case["expect"]["evidence"][0]
    version = label["version_id"]
    quote = fold(label.get("passage", case["expect"].get("claim", "")))
    with engine.connect() as connection:
        proof = oracle(connection, label, quote)
    queued = []
    parents = []
    original = stage3.version_passages

    def record(conn, versions, *args):
        queued.extend(versions)
        for row, position in original(conn, versions, *args):
            parents.append(row)
            yield row, position

    request = SearchRequest(
        query=case["query"][:320],
        filters=SearchFilters(topic=case["expect"].get("retrieval_topic")),
    )
    with (
        patch.object(stage3, "version_passages", record),
        patch.object(stage3, "PACKAGE_LIMIT", 5000),
    ):
        package = stage3.retrieve_evidence(engine, request)
    expected_parents = [
        row
        for row in parents
        if row.citations[0].version == version and row.id in proof["supporting_ids"]
    ]
    child = any(
        quote in fold(p.quote)
        for parent in expected_parents
        for p in split_passages(parent)
    )
    rank = first_rank(
        package.results,
        lambda item: (
            item.evidence.source.version == version
            and quote in fold(item.evidence.quote)
        ),
    )
    doc_rank = first_rank(package.documents, lambda doc: doc.id == version)
    if package.availability == "service_unavailable":
        cause = "execution_failure"
    elif not proof["supporting_ids"]:
        cause = "unverified_or_restricted"
    elif not doc_rank:
        cause = "not_discovered"
    elif version not in queued:
        cause = "outside_selected_versions"
    elif not expected_parents:
        cause = "outside_parent_cutoff"
    elif not child:
        cause = "split_across_children"
    elif not rank:
        cause = "child_lexical_gate"
    elif rank > 24:
        cause = "outside_package"
    elif rank > 5:
        cause = "outside_top_five"
    else:
        cause = "top_five"
    return {
        "id": case["id"],
        "form": case["form"],
        "component": case["component"],
        "oracle": bool(proof["supporting_ids"]),
        "doc_rank": doc_rank,
        "passage_rank": rank,
        "parent_hits": len(expected_parents),
        "child_hit": child,
        "cause": cause,
    }


def main():
    cases = [row for row in frozen() if row["component"] == "grounding"]
    old = json.loads(
        (ROOT / "benchmarks/phase7-stage3/confirmation.json").read_bytes()
    )["cases"]
    cases.extend(
        {**row, "component": "previous_native_engineering"}
        for row in old
        if row["form"].startswith("native-")
    )
    output = CHECKPOINT / "passage-loss.json"
    data = json.loads(output.read_bytes()) if output.exists() else {"rows": []}
    completed = {row["id"] for row in data["rows"]}
    engine = connect()
    try:
        for case in cases:
            if case["id"] in completed:
                continue
            data["rows"].append(trace(engine, case))
            save(output, data)
    finally:
        engine.dispose()
    print(Counter((r["component"], r["cause"]) for r in data["rows"]), flush=True)


if __name__ == "__main__":
    main()

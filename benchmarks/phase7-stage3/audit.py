"""Stage 3 opening decomposition using frozen Stage 2 cases and archived evidence."""

import json
from collections import Counter
from hashlib import sha256
from pathlib import Path
from time import monotonic
from urllib.parse import urlsplit

from app.chat.language import canonical_query
from app.chat.phase7_evaluate import fold
from app.ingestion.__main__ import save
from app.knowledge.__main__ import connect
from app.knowledge.disclosure import restricted_passage
from app.knowledge.evaluate import QueryVectors
from app.knowledge.phase7_integrity import inspect
from app.knowledge.retrieval import KnowledgeService, SearchFilters, SearchRequest
from sqlalchemy import text

ROOT = Path(__file__).resolve().parents[2]
HERE = ROOT / "benchmarks/phase7-stage3"
CHECKPOINT = HERE / "checkpoints"
DATASET_SHA256 = "9d911b07940812dff6dff889ca02cc06be68924df2e6ee2caef5d47fe62910a6"


def frozen():
    dataset = (ROOT / "data/reports/phase7h-component-scenarios.json").read_bytes()
    if sha256(dataset).hexdigest() != DATASET_SHA256:
        raise ValueError("The exposed fixture differs from the Stage 2 checksum")
    return [
        row
        for row in json.loads(dataset)
        if row["component"] in {"documents", "grounding"}
    ]


def url_key(value):
    parts = urlsplit(value)
    return parts.hostname, parts.path.rstrip("/"), parts.query


def integrity(engine):
    snapshot = inspect(engine)
    supplemental = {}
    with engine.connect() as connection, connection.begin():
        connection.execute(
            text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
        )
        for table in (
            "kb_version",
            "kb_resource",
            "kb_document",
            "kb_evidence",
            "kb_documentary_fact",
        ):
            checksum = sha256()
            count = 0
            key = "1" if table == "kb_documentary_fact" else "t.id"
            for value in connection.scalars(
                text(f"SELECT to_jsonb(t)::text FROM {table} t ORDER BY {key}")
            ):
                checksum.update(value.encode("utf8") + b"\n")
                count += 1
            supplemental[table] = {"size": count, "sha256": checksum.hexdigest()}
    return {
        "tables": snapshot["tables"],
        "model": snapshot["embedding_model"],
        "provenance": supplemental,
    }


ORACLE = text("""
    SELECT v.title,v.active,v.review_status,r.url,c.id,c.body,e.section,e.page,e.table_no,e.row_no
    FROM kb_version v JOIN kb_resource r ON r.id=v.resource_id
    LEFT JOIN kb_evidence e ON e.version_id=v.id AND e.active
    LEFT JOIN kb_chunk c ON c.id=e.chunk_id AND c.active
    WHERE v.id=:version ORDER BY e.page NULLS LAST,e.table_no,e.row_no,c.id
""")


def oracle(connection, target, marker):
    rows = list(
        connection.execute(ORACLE, {"version": target["version_id"]}).mappings()
    )
    eligible = [
        row
        for row in rows
        if row["body"]
        and row["active"]
        and row["review_status"] != "WITHHELD"
        and not restricted_passage(row["body"], row["url"])
    ]
    literal = [row["id"] for row in eligible if marker and marker in fold(row["body"])]
    same_title = (
        connection.scalar(
            text("""
            SELECT count(*) FROM kb_version WHERE active AND title=:title
        """),
            {"title": rows[0]["title"]},
        )
        if rows
        else 0
    )
    return {
        "exists": bool(rows),
        "eligible_passages": len(eligible),
        "supporting_ids": sorted(set(literal)),
        "same_title_versions": same_title,
        "url_matches": bool(rows and url_key(rows[0]["url"]) == url_key(target["url"])),
    }


def first_rank(rows, predicate):
    return next((rank for rank, row in enumerate(rows, 1) if predicate(row)), 0)


def classify(row):
    if not row["oracle"]["exists"]:
        return "A"
    if not row["oracle"]["eligible_passages"]:
        return "B"
    if not row["oracle"]["url_matches"]:
        return "I"
    if row["kind"] == "grounding" and not row["oracle"]["supporting_ids"]:
        return "literal_unverified"
    if not row["wide_version_rank"]:
        return "E"
    if row["wide_version_rank"] > 5:
        return "F"
    if row["kind"] == "grounding" and not row["wide_passage_rank"]:
        return "G"
    if row["kind"] == "grounding" and "claim" in row["strict_failures"]:
        return "H"
    return (
        "recovered_in_control"
        if not 0 < row["production_url_rank"] <= 5
        else "verified"
    )


def run():
    baseline = ROOT / "benchmarks/phase7-stage2/checkpoints/exposed350.json"
    prior = {r["id"]: r for r in json.loads(baseline.read_bytes())["results"]}
    output = CHECKPOINT / "opening.json"
    data = (
        json.loads(output.read_bytes())
        if output.exists()
        else {
            "dataset_sha256": DATASET_SHA256,
            "commit": "655a9bf",
            "rows": [],
            "pending": [],
        }
    )
    engine = connect()
    try:
        if "integrity" not in data:
            data["integrity"] = integrity(engine)
            save(output, data)
        service = KnowledgeService(engine, QueryVectors())
        done = {row["id"] for row in data["rows"]}
        cases = frozen()
        for case in cases:
            if case["id"] in done:
                continue
            expect = case["expect"]
            target = expect["evidence"][0]
            marker = fold(expect.get("claim") or "")
            with engine.connect() as connection:
                reference = oracle(connection, target, marker)
            start = monotonic()
            result = service.search(
                SearchRequest(
                    mode="hybrid",
                    query=canonical_query(case["query"])[:320],
                    limit=30,
                    candidates=50,
                    filters=SearchFilters(topic=expect["retrieval_topic"]),
                    document_first=True,
                )
            )
            row = {
                "id": case["id"],
                "kind": case["component"],
                "form": case["form"],
                "production_url_rank": prior[case["id"]]["production_rank"],
                "strict_failures": prior[case["id"]].get("failure_checks", []),
                "oracle": reference,
                "status": result.availability,
                "latency_ms": round((monotonic() - start) * 1000, 2),
                "wide_version_rank": first_rank(
                    result.results,
                    lambda item, version=target["version_id"]: any(
                        c.version == version for c in item.citations
                    ),
                ),
                "wide_passage_rank": first_rank(
                    result.results,
                    lambda item, ids=reference["supporting_ids"], version=target["version_id"]: (
                        bool(
                            item.id in ids
                            and any(c.version == version for c in item.citations)
                        )
                    ),
                ),
            }
            row["diagnosis"] = classify(row)
            data["rows"].append(row)
            done.add(case["id"])
            data["pending"] = [c["id"] for c in cases if c["id"] not in done]
            save(output, data)
            if len(done) % 20 == 0:
                print(
                    len(done), Counter(r["diagnosis"] for r in data["rows"]), flush=True
                )
    finally:
        engine.dispose()


if __name__ == "__main__":
    run()

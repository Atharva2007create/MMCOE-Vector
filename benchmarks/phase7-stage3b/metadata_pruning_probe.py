"""Compare a one-statement zero-rank short circuit against the Stage 3 metadata SQL."""

import json
import re
import subprocess
from statistics import median
from time import monotonic

from metadata_parity import (
    CHECKPOINT,
    COMMON_METADATA,
    EVIDENCE_JOIN,
    METADATA_WORD,
    ROOT,
    TOPIC_FAMILY,
    SearchFilters,
    canonical_query,
    connect,
    document_keywords,
    query_conditions,
    save,
)
from sqlalchemy import text


def main():
    source = subprocess.check_output(
        ["git", "show", "8f6fb23:backend/app/knowledge/retrieval.py"],
        cwd=ROOT,
        encoding="utf8",
    )
    before = re.search(
        r'text\(f"""(WITH labels AS MATERIALIZED .*?LIMIT :candidate)"""\)',
        source,
        re.DOTALL,
    )[1]
    expression = re.search(
        r"(ts_rank_cd\(c.search_vector .*?\)\)) DESC,", before, re.DOTALL
    )[1]
    query = "websearch_to_tsquery('simple', array_to_string(CAST(:metadata_terms AS text[]), ' OR '))"
    optimized = before.replace(
        "v.document_id, c.id, e.page", "v.document_id, e.chunk_id AS id, e.page", 1
    )
    optimized = optimized.replace(
        "JOIN kb_chunk c ON c.id=e.chunk_id {EVIDENCE_JOIN}\n                    WHERE {where_metadata} AND {active}",
        "{EVIDENCE_JOIN} WHERE {where_metadata} AND e.chunk_id IS NOT NULL\n"
        " AND NOT EXISTS (SELECT 1 FROM kb_chunk inactive WHERE inactive.id=e.chunk_id AND NOT inactive.active)",
        1,
    )
    optimized = optimized.replace(
        expression,
        f"CASE WHEN c.search_vector @@ {query} OR to_tsvector('simple',coalesce(e.section,'')) @@ {query} "
        f"THEN {expression} ELSE 0 END",
        1,
    )
    assert optimized != before and "inactive.id" in optimized
    cases = json.loads(
        (ROOT / "data/reports/phase7h-component-scenarios.json").read_bytes()
    )
    targets = {"grounding-37", "grounding-12", "grounding-30", "documents-36"}
    rows = []
    engine = connect()
    try:
        with engine.connect() as conn, conn.begin():
            conn.exec_driver_sql(
                "SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY"
            )
            conn.exec_driver_sql("SET LOCAL statement_timeout='12s'")
            for case in cases:
                if case["id"] not in targets:
                    continue
                topic = case["expect"]["retrieval_topic"]
                where, params = query_conditions(SearchFilters(topic=topic))
                keyword, _ = document_keywords(canonical_query(case["query"]), topic)
                params.update(
                    metadata_terms=sorted(
                        set(METADATA_WORD.findall(keyword)) - COMMON_METADATA
                    ),
                    authority=TOPIC_FAMILY.get(topic),
                    candidate=30,
                )
                times = [[], []]
                outputs = [None, None]
                for index in (0, 1, 1, 0):
                    sql = (before, optimized)[index].format(
                        where_metadata=where,
                        EVIDENCE_JOIN=EVIDENCE_JOIN,
                        active="c.active",
                    )
                    start = monotonic()
                    outputs[index] = list(conn.scalars(text(sql), params))
                    times[index].append(1000 * (monotonic() - start))
                row = {
                    "id": case["id"],
                    "same_order": outputs[0] == outputs[1],
                    "before_ms": round(median(times[0]), 2),
                    "pruned_ms": round(median(times[1]), 2),
                }
                rows.append(row)
                print(row, flush=True)
    finally:
        engine.dispose()
    save(CHECKPOINT / "metadata-pruning-probe.json", rows)
    assert all(r["same_order"] for r in rows)


if __name__ == "__main__":
    main()

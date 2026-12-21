"""Check metadata SQL order against the Stage 3 version using frozen exposed queries."""

import json
import re
import subprocess
from pathlib import Path
from time import monotonic

from app.chat.language import canonical_query
from app.ingestion.__main__ import save
from app.knowledge.__main__ import connect
from app.knowledge.metadata_rank import rank_metadata
from app.knowledge.retrieval import (
    COMMON_METADATA,
    EVIDENCE_JOIN,
    METADATA_WORD,
    TOPIC_FAMILY,
    SearchFilters,
    document_keywords,
    query_conditions,
)
from sqlalchemy import text

ROOT = Path(__file__).resolve().parents[2]
CHECKPOINT = ROOT / "benchmarks/phase7-stage3b/checkpoints"


def main():
    source = subprocess.check_output(
        ["git", "show", "8f6fb23:backend/app/knowledge/retrieval.py"],
        cwd=ROOT,
        text=True,
        encoding="utf-8",
    )
    sql = re.search(
        r'text\(f"""(WITH labels AS MATERIALIZED .*?LIMIT :candidate)"""\)',
        source,
        re.DOTALL,
    )[1]
    dataset = json.loads(
        (ROOT / "data/reports/phase7h-component-scenarios.json").read_bytes()
    )
    selected = {
        "grounding-37",
        "grounding-12",
        "grounding-30",
        "grounding-22",
        "documents-36",
        "documents-11",
        "documents-47",
        "grounding-48",
    }
    evaluated = []
    engine = connect()
    try:
        with engine.connect() as conn, conn.begin():
            conn.exec_driver_sql(
                "SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY"
            )
            conn.exec_driver_sql("SET LOCAL statement_timeout='12s'")
            for case in dataset:
                if case["id"] not in selected:
                    continue
                topic = case["expect"]["retrieval_topic"]
                where, params = query_conditions(SearchFilters(topic=topic))
                keywords, _ = document_keywords(canonical_query(case["query"]), topic)
                params.update(
                    metadata_terms=sorted(
                        set(METADATA_WORD.findall(keywords)) - COMMON_METADATA
                    ),
                    candidate=30,
                    authority=TOPIC_FAMILY.get(topic),
                )
                start = monotonic()
                old = list(
                    conn.scalars(
                        text(
                            sql.format(
                                EVIDENCE_JOIN=EVIDENCE_JOIN,
                                where_metadata=where,
                                active="c.active",
                            )
                        ),
                        params,
                    )
                )
                old_ms = round((monotonic() - start) * 1000, 2)
                start = monotonic()
                new = rank_metadata(conn, params, where, EVIDENCE_JOIN, "c.active")
                row = {
                    "id": case["id"],
                    "old_ms": old_ms,
                    "batched_ms": round((monotonic() - start) * 1000, 2),
                    "ordered_ids_equal": old == new,
                    "count": len(old),
                }
                evaluated.append(row)
                print(row, flush=True)
        save(CHECKPOINT / "metadata-parity.json", evaluated)
        assert all(row["ordered_ids_equal"] for row in evaluated)
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()

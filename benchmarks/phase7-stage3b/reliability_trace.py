"""Replay the existing five-user lane and identify the SQL that exceeds its deadline."""

import json
import re
import sys
from pathlib import Path
from time import monotonic

from app.ingestion.__main__ import save
from sqlalchemy import event, text

ROOT = Path(__file__).resolve().parents[2]
CHECKPOINT = ROOT / "benchmarks/phase7-stage3b/checkpoints"
sys.path.insert(0, str(ROOT / "benchmarks/phase7-stage2"))
sys.path.insert(0, str(ROOT / "benchmarks/phase7-stage3"))
from audit import integrity
from run import LOGGER, Capture, code_fingerprint, connect, load_exposed, reliability


def operation(statement):
    known = {
        "body_query AS": "document_catalogue",
        "top_documents AS": "metadata_passage_ranking",
        "AS all_hits": "keyword_membership",
        "all_hits AS": "keyword_membership",
        "AS rank": "keyword_rank_batch",
        "AS hits(id, rank, exact)": "keyword_merge",
        "embedding <=>": "vector_ranking",
        "row_number() OVER": "pinned_passages",
        "set_config": "transaction_limits",
        "FROM kb_fact": "structured",
        "kb_chunk c ON c.id=e.chunk_id": "evidence_lookup",
    }
    return next(
        (kind for marker, kind in known.items() if marker in statement), "other"
    )


def main():
    engine = connect()
    output = CHECKPOINT / ("reliability-control-" + sys.argv[1] + ".json")
    trace_path = output.with_name(output.stem + "-sql.json")
    if (
        output.exists()
        and not json.loads(output.read_bytes())["pending"]
        and trace_path.exists()
    ):
        return
    prior = json.loads(
        (ROOT / "benchmarks/phase7-stage3/checkpoints/reliability.json").read_bytes()
    )
    if not output.exists():
        save(
            output,
            {
                "run_id": code_fingerprint(),
                "dataset_sha256": prior["dataset_sha256"],
                "runs": {"sequential-1": prior["runs"]["sequential-1"]},
                "pending": ["users-5"],
            },
        )
    recorded = []
    failed = []

    def begin(conn, cursor, statement, parameters, context, executemany):
        context.s3b_started = monotonic()

    def observe(conn, cursor, statement, parameters, context, executemany):
        if hasattr(context, "s3b_started"):
            recorded.append(
                {
                    "operation": operation(statement),
                    "ms": round((monotonic() - context.s3b_started) * 1000, 2),
                }
            )

    def error(ctx):
        code = getattr(ctx.original_exception, "sqlstate", None)
        if code and ctx.statement:
            op = operation(ctx.statement)
            recorded.append({"operation": op, "sqlstate": code})
            if code == "57014" and re.match(
                r"\s*(?:WITH|SELECT)\b", ctx.statement, re.IGNORECASE
            ):
                failed.append((op, ctx.statement, ctx.parameters))

    event.listen(engine, "before_cursor_execute", begin)
    event.listen(engine, "after_cursor_execute", observe)
    event.listen(engine, "handle_error", error)
    handler = Capture()
    LOGGER.addHandler(handler)
    LOGGER.setLevel("INFO")
    try:
        if not (CHECKPOINT / "opening-integrity.json").exists():
            save(CHECKPOINT / "opening-integrity.json", integrity(engine))
        with engine.connect() as conn:
            db = dict(
                conn.execute(
                    text("""SELECT version() AS postgres,
                current_setting('statement_timeout') AS timeout,
                pg_postmaster_start_time() AS started,
                (SELECT extversion FROM pg_extension WHERE extname='vector') AS pgvector,
                (SELECT count(*) FROM pg_stat_activity WHERE wait_event_type='Lock') AS blocked
            """)
                )
                .mappings()
                .one()
            )
        reliability(engine, load_exposed(), output, code_fingerprint())
        save(trace_path, {"server": db, "statements": recorded})
        if failed:
            op, statement, params = failed[0]
            with engine.connect() as conn, conn.begin():
                conn.exec_driver_sql("SET TRANSACTION READ ONLY")
                # Only the isolated diagnostic EXPLAIN gets a bounded longer budget.
                conn.exec_driver_sql("SET LOCAL statement_timeout='12s'")
                result = conn.exec_driver_sql(
                    "EXPLAIN (ANALYZE, BUFFERS, TIMING OFF, FORMAT JSON) " + statement,
                    params,
                ).scalar_one()
            save(
                output.with_name(output.stem + "-plan.json"),
                {"operation": op, "plan": result},
            )
    finally:
        LOGGER.removeHandler(handler)
        engine.dispose()


if __name__ == "__main__":
    main()

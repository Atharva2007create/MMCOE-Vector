"""Transactional storage for an already prepared corpus and cached embeddings."""

import json
import sqlite3
from collections import Counter
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

from sqlalchemy import MetaData, Table, text
from sqlalchemy.dialects.postgresql import insert

from .common import PROCESSING_VERSION, stable_id
from .embeddings import MODEL_ID, vector_literal

TABLES = (
    "source",
    "resource",
    "document",
    "version",
    "domain",
    "category",
    "issue",
    "chunk",
    "chunk_category",
    "evidence",
    "fact",
)
MUTABLE = {"resource", "version", "chunk", "evidence", "fact"}
ACTIVE = ("evidence", "fact", "chunk", "version")


class EmbeddingCache:
    def __init__(self, filename: Path):
        self.connection = sqlite3.connect(filename, timeout=30)
        self.connection.execute("""CREATE TABLE IF NOT EXISTS embedding (
            model text NOT NULL, content_hash text NOT NULL,
            vector text NOT NULL, PRIMARY KEY (model, content_hash))""")

    def close(self):
        self.connection.close()

    def get(self, content_hash):
        result = self.connection.execute(
            "SELECT vector FROM embedding WHERE model = ? AND content_hash = ?",
            (MODEL_ID, content_hash),
        ).fetchone()
        return result[0] if result else None

    def fill(self, chunks, encoder, batch_size):
        unique = {c["content_hash"]: c for c in chunks}
        missing = [chunk for key, chunk in unique.items() if self.get(key) is None]
        # Similar lengths in the same batch minimise padding and inference cost.
        missing.sort(key=lambda chunk: chunk["tokens"])
        for offset in range(0, len(missing), batch_size):
            batch = missing[offset : offset + batch_size]
            vectors = encoder.encode([chunk["body"] for chunk in batch])
            rows = [
                (MODEL_ID, chunk["content_hash"], vector_literal(vector))
                for chunk, vector in zip(batch, vectors, strict=True)
            ]
            with self.connection:
                self.connection.executemany(
                    "INSERT OR IGNORE INTO embedding VALUES (?, ?, ?)", rows
                )
        return {
            "unique_contents": len(unique),
            "generated": len(missing),
            "reused": len(unique) - len(missing),
        }


def snapshot_stats(data):
    facts = Counter((fact["kind"], fact["status"]) for fact in data["fact"].values())
    return {
        "unique_artifacts": len({version["artifact_id"] for version in data["version"].values()}),
        "documents_with_chunks": len({chunk["document_id"] for chunk in data["chunk"].values()}),
        "facts": {f"{kind}:{status}": count for (kind, status), count in sorted(facts.items())},
        "chunk_categories": len(
            {value["category_id"] for value in data["chunk_category"].values()}
        ),
    }


def table_models(connection):
    """Use reflected SQLAlchemy relations for the versioned migration schema."""
    metadata = MetaData()
    return {name: Table(f"kb_{name}", metadata, autoload_with=connection) for name in TABLES}


def upsert(connection, table, values, update):
    for offset in range(0, len(values), 200):
        batch = []
        for original in values[offset : offset + 200]:
            row = dict(original)
            for key in ("published_on", "effective_on", "event_date"):
                if row.get(key):
                    row[key] = date.fromisoformat(row[key])
            if row.get("retrieved_at"):
                row["retrieved_at"] = datetime.fromisoformat(row["retrieved_at"])
            if row.get("amount") is not None:
                row["amount"] = Decimal(row["amount"])
            batch.append(row)
        stmt = insert(table).values(batch)
        stmt = (
            stmt.on_conflict_do_update(
                index_elements=list(table.primary_key.columns),
                set_={key: stmt.excluded[key] for key in update},
            )
            if update
            else stmt.on_conflict_do_nothing()
        )
        connection.execute(stmt)


def record_conflicts(connection):
    """Flag conflicting verified values for identical structured coordinates."""
    connection.execute(
        text("""WITH changed AS (
        UPDATE kb_fact f SET status='CONFLICTING' FROM (
            SELECT logical_id FROM kb_fact WHERE active AND status IN ('VERIFIED', 'CONFLICTING')
            GROUP BY logical_id HAVING count(DISTINCT (amount, event_date)) > 1
        ) AS disagreement WHERE f.logical_id=disagreement.logical_id AND f.active
        AND f.status IN ('VERIFIED', 'CONFLICTING') RETURNING f.logical_id, f.id
    ) INSERT INTO kb_issue (id, kind, details)
    SELECT 'conflict:' || logical_id, 'discrepancy', jsonb_build_object(
        'logical_id', logical_id, 'fact_ids', jsonb_agg(id ORDER BY id), 'status', 'CONFLICTING')
    FROM changed GROUP BY logical_id
    ON CONFLICT (id) DO UPDATE SET details=excluded.details""")
    )


def persist(engine, data, report, cache):
    corpus_hash = stable_id(
        *(
            sorted((str(key), stable_id(row)) for key, row in data[table].items())
            for table in TABLES
        )
    )
    run_id = stable_id(PROCESSING_VERSION, corpus_hash, MODEL_ID)
    with engine.begin() as connection:
        connection.execute(text("SET LOCAL statement_timeout = '120s'"))
        # A full published snapshot advances atomically. A partial sample never calls this path.
        connection.execute(text("SELECT pg_advisory_xact_lock(2656156)"))
        if connection.scalar(
            text("SELECT EXISTS(SELECT 1 FROM kb_run WHERE id=:id AND finished_at IS NOT NULL)"),
            {"id": run_id},
        ):
            latest = connection.scalar(
                text("SELECT id FROM kb_run ORDER BY finished_at DESC NULLS LAST LIMIT 1")
            )
            if latest == run_id:
                return {"run_id": run_id, "unchanged": True}
        models = table_models(connection)
        for name in ACTIVE:
            connection.execute(
                models[name].update().where(models[name].c.active.is_(True)).values(active=False)
            )
        for name in TABLES:
            values = list(data[name].values())
            if name == "chunk_category":
                # Classification rows are tied to a processing-version chunk ID.
                upsert(connection, models[name], values, ())
                continue
            update = ()
            if values and name in MUTABLE:
                update = {
                    "resource": ("status",),
                    "version": ("active", "review_status"),
                    "fact": ("active", "status"),
                }.get(name, ("active",))
            upsert(connection, models[name], values, update)
        record_conflicts(connection)
        all_chunks = list(data["chunk"].values())
        for offset in range(0, len(all_chunks), 200):
            chunks = all_chunks[offset : offset + 200]
            embeddings = [
                {"chunk": c["id"], "model": MODEL_ID, "vector": cache.get(c["content_hash"])}
                for c in chunks
            ]
            if any(row["vector"] is None for row in embeddings):
                raise ValueError("missing compatible cached embedding")
            connection.execute(
                text("""INSERT INTO kb_embedding (chunk_id, model_id, embedding)
                VALUES (:chunk, :model, CAST(:vector AS vector)) ON CONFLICT DO NOTHING"""),
                embeddings,
            )
        connection.execute(
            text("""INSERT INTO kb_run (id, processing_version, corpus_hash, finished_at, details)
                VALUES (:id, :version, :hash, now(), CAST(:details AS jsonb))
                ON CONFLICT (id) DO UPDATE SET finished_at = now(), details = excluded.details"""),
            {
                "id": run_id,
                "version": PROCESSING_VERSION,
                "hash": corpus_hash,
                "details": json.dumps(report),
            },
        )
    return {"run_id": run_id, "unchanged": False}


def database_stats(engine):
    with engine.connect() as connection:
        counts = {
            name: connection.scalar(text(f"SELECT count(*) FROM kb_{name}"))
            for name in (*TABLES, "embedding", "run")
        }
        counts["active"] = {
            name: connection.scalar(text(f"SELECT count(*) FROM kb_{name} WHERE active"))
            for name in ACTIVE
        }
        counts["active_embeddings"] = connection.scalar(
            text("""SELECT count(*) FROM kb_embedding e
            JOIN kb_chunk c ON c.id=e.chunk_id WHERE c.active AND e.model_id=:model"""),
            {"model": MODEL_ID},
        )
        counts["knowledge_storage_bytes"] = connection.scalar(
            text("""SELECT CAST(COALESCE(sum(pg_total_relation_size(c.oid)), 0) AS bigint)
            FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
            WHERE n.nspname=current_schema() AND c.relkind='r' AND left(c.relname, 3)='kb_'""")
        )
        counts["classified_documents"] = connection.scalar(
            text("""SELECT count(DISTINCT c.document_id)
            FROM kb_chunk c JOIN kb_chunk_category cc ON cc.chunk_id=c.id WHERE c.active""")
        )
        counts["dimensions"] = list(
            connection.scalars(
                text("SELECT DISTINCT vector_dims(embedding) FROM kb_embedding ORDER BY 1")
            )
        )
        counts["active_quarantined_paths"] = connection.scalar(
            text("""SELECT count(*) FROM kb_version WHERE active
            AND (extracted_path NOT LIKE 'data/extracted/%' AND extracted_path NOT LIKE 'data/reports/scan-review/%'
                 OR raw_path NOT LIKE 'data/raw/%' AND raw_path NOT LIKE 'data/reports/scan-review/%')""")
        )
        counts["invalid_active_evidence"] = connection.scalar(
            text("""SELECT count(*) FROM kb_evidence e
            JOIN kb_version v ON v.id=e.version_id LEFT JOIN kb_chunk c ON c.id=e.chunk_id
            WHERE e.active AND (NOT v.active OR (c.id IS NOT NULL AND (NOT c.active OR c.document_id<>v.document_id)))""")
        )
        counts["indexes"] = list(
            connection.scalars(
                text("""SELECT indexname FROM pg_indexes
            WHERE schemaname=current_schema() AND indexname IN ('kb_embedding_cosine', 'kb_chunk_fts') ORDER BY 1""")
            )
        )
        counts["facts"] = {
            f"{kind}:{status}": count
            for kind, status, count in connection.execute(
                text(
                    "SELECT kind, status, count(*) FROM kb_fact WHERE active GROUP BY kind,status ORDER BY kind,status"
                )
            )
        }
        return counts

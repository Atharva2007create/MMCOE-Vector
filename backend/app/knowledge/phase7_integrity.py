"""Record comparable Phase 7 integrity hashes without changing PostgreSQL or model files."""

import argparse
import json
from hashlib import file_digest, sha256
from pathlib import Path

from sqlalchemy import text

from app.ingestion.__main__ import DATA, save
from app.knowledge.__main__ import connect
from app.knowledge.embeddings import MODEL_ID, LocalEncoder

TABLES = {
    "kb_fact": "id",
    "kb_chunk": "id",
    "kb_embedding": "chunk_id,model_id",
    "kb_source": "id",
    "kb_category": "id",
    "kb_domain": "id",
}


def inspect(engine):
    report = {"tables": {}, "embedding_model": MODEL_ID}
    with engine.connect() as connection, connection.begin():
        connection.execute(text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY"))
        connection.execute(text("SET LOCAL statement_timeout=60000"))
        for name, order in TABLES.items():
            digest = sha256()
            count = 0
            for row in connection.scalars(
                text(f"SELECT to_jsonb(t)::text FROM {name} t ORDER BY {order}")
            ):
                digest.update(row.encode("utf-8") + b"\n")
                count += 1
            report["tables"][name] = {"rows": count, "sha256": digest.hexdigest()}
        report["db"] = {
            "migration": connection.scalar(text("SELECT version_num FROM alembic_version")),
            "server": connection.scalar(text("SHOW server_version")),
            "pgvector": connection.scalar(
                text("SELECT extversion FROM pg_extension WHERE extname='vector'")
            ),
        }
    report["query_dimensions"] = len(LocalEncoder().encode(["admission in Pune"], "query")[0])
    model = DATA / "processed" / "phase3-generation" / "qwen2.5-1.5b-instruct-q4_k_m.gguf"
    with model.open("rb") as stream:
        report["qwen_sha256"] = file_digest(stream, "sha256").hexdigest()
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--compare", type=Path)
    args = parser.parse_args()
    engine = connect()
    try:
        report = inspect(engine)
    finally:
        engine.dispose()
    if args.compare:
        previous = json.loads(args.compare.read_text(encoding="utf-8"))
        report["unchanged"] = all(previous.get(key) == value for key, value in report.items())
    save(args.output, report)
    print(json.dumps(report, indent=2))
    if report.get("unchanged") is False:
        raise SystemExit(1)


if __name__ == "__main__":
    main()

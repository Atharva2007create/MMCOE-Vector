"""Phase 2 developer entry points. All corpus inputs and outputs stay local."""

import argparse
import json
import sys

from sqlalchemy.exc import SQLAlchemyError

from app.core.settings import Settings
from app.db.session import create_database_engine
from app.ingestion.__main__ import DATA, read_json, save

from .common import PROCESSING_VERSION
from .corpus import audit_snapshot, build_corpus
from .embeddings import MODEL_ID, LocalEncoder
from .store import EmbeddingCache, database_stats, persist, snapshot_stats
from .structured import StructuredImporter

DIRECTORY = DATA / "processed" / "knowledge"
SNAPSHOT = DIRECTORY / "snapshot.json"


def prepare(args):
    model = LocalEncoder(threads=args.threads)
    importer = StructuredImporter()
    data, report = build_corpus(model.token_count, args.sample, importer)
    if args.sample is None:
        report["verified_supplements"] = importer.import_supplements(data)
        report["active_versions"] += report["verified_supplements"]
        report["counts"] = {key: len(rows) for key, rows in data.items()}
    report.update(
        snapshot_stats(data),
        processing_version=PROCESSING_VERSION,
        model_id=MODEL_ID,
        sample_per_source=args.sample,
    )
    print(json.dumps(report, ensure_ascii=False), flush=True)
    DIRECTORY.mkdir(parents=True, exist_ok=True)
    destination = SNAPSHOT if args.sample is None else DIRECTORY / "sample.json"
    save(
        destination,
        {"report": report, "data": {key: list(rows.values()) for key, rows in data.items()}},
    )
    return destination


def read_snapshot(path):
    snapshot = read_json(path)
    report = snapshot["report"]
    if report["processing_version"] != PROCESSING_VERSION or report["model_id"] != MODEL_ID:
        raise ValueError(
            "prepared snapshot is incompatible with this processing or embedding version"
        )
    data = {
        key: {row["id"]: row for row in rows}
        if key != "chunk_category"
        else {(row["chunk_id"], row["category_id"]): row for row in rows}
        for key, rows in snapshot["data"].items()
    }
    return data, report


def connect():
    engine = create_database_engine(Settings(_env_file=DATA.parent / ".env"))
    if engine is None:
        raise ValueError(
            "Configure the project PostgreSQL connection before using the knowledge store"
        )
    return engine


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    prepare_command = sub.add_parser("prepare", help="Prepare a local snapshot from Phase 1")
    prepare_command.add_argument(
        "--sample", type=int, help="Maximum collected versions per source family"
    )
    prepare_command.add_argument("--threads", type=int, default=2)
    embed_command = sub.add_parser("embed", help="Generate and cache local embeddings")
    embed_command.add_argument("--sample", action="store_true")
    embed_command.add_argument("--batch-size", type=int, default=12)
    embed_command.add_argument("--threads", type=int, default=2)
    sub.add_parser("load", help="Publish a complete prepared and embedded snapshot")
    sub.add_parser("audit", help="Verify the prepared snapshot and retained local evidence")
    sub.add_parser("status", help="Inspect live PostgreSQL knowledge counts")
    search_command = sub.add_parser("search", help="Retrieve internal source evidence")
    search_command.add_argument("query")
    search_command.add_argument(
        "--mode", choices=("keyword", "semantic", "hybrid", "structured"), default="hybrid"
    )
    search_command.add_argument("--filters", default="{}", help="JSON metadata filters")
    evaluation = sub.add_parser(
        "evaluate", help="Compare retrieval modes using the grounded evaluation set"
    )
    evaluation.add_argument("--limit", type=int, default=5)
    args = parser.parse_args()
    try:
        if hasattr(args, "threads") and not 1 <= args.threads <= 8:
            parser.error("--threads must be between 1 and 8")
        if args.command == "prepare":
            if args.sample is not None and args.sample < 1:
                parser.error("--sample must be positive")
            prepare(args)
            return 0
        if args.command in {"load", "embed", "audit"}:
            sample = args.command == "embed" and args.sample
            data, report = read_snapshot(DIRECTORY / "sample.json" if sample else SNAPSHOT)
            print(json.dumps(audit_snapshot(data)), flush=True)
            if args.command == "audit":
                return 0
            cache = EmbeddingCache(DIRECTORY / "embeddings.sqlite3")
            try:
                if args.command == "embed":
                    if not 1 <= args.batch_size <= 32:
                        parser.error("--batch-size must be between 1 and 32")
                    print(
                        json.dumps(
                            cache.fill(
                                data["chunk"].values(),
                                LocalEncoder(threads=args.threads),
                                args.batch_size,
                            )
                        )
                    )
                else:
                    if report["sample_per_source"] is not None:
                        raise ValueError(
                            "a sample snapshot cannot replace the active knowledge base"
                        )
                    engine = connect()
                    try:
                        print(json.dumps(persist(engine, data, report, cache)))
                    finally:
                        engine.dispose()
            finally:
                cache.close()
            return 0
        engine = connect()
        try:
            if args.command == "status":
                print(json.dumps(database_stats(engine), ensure_ascii=False))
            elif args.command == "evaluate":
                from .evaluate import evaluate

                print(json.dumps(evaluate(engine, args.limit), ensure_ascii=False))
            else:
                from .retrieval import KnowledgeService, SearchFilters, SearchRequest

                request = SearchRequest(
                    query=args.query,
                    mode=args.mode,
                    filters=SearchFilters.model_validate_json(args.filters),
                )
                print(KnowledgeService(engine).search(request).model_dump_json(exclude_none=True))
        finally:
            engine.dispose()
        return 0
    except SQLAlchemyError as exc:
        print(f"Knowledge operation failed in PostgreSQL ({type(exc).__name__}).", file=sys.stderr)
    except (OSError, ValueError) as exc:
        print(f"Knowledge operation failed: {exc}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())

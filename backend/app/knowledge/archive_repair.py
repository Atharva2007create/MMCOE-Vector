"""Audit the local official archive and add reviewer-checked searchable passages."""

import argparse
import json
from collections import Counter
from functools import lru_cache
from hashlib import file_digest
from pathlib import Path

from bs4 import BeautifulSoup
from sqlalchemy import text

from app.ingestion.__main__ import DATA, save
from app.ingestion.access import CANDIDATES, in_scope

from .__main__ import connect
from .common import PROCESSING_VERSION, search_form, stable_id
from .corpus import PERSON_COLUMNS, RISK, TABULAR_ADMISSION, add_evidence, configs
from .embeddings import MODEL_ID, LocalEncoder, vector_literal
from .store import table_models, upsert

VERSIONS = text("""
    WITH coverage AS (
        SELECT e.version_id,
          count(DISTINCT c.id) FILTER (WHERE e.active AND c.active) AS passages,
          count(DISTINCT c.id) FILTER (WHERE NOT e.active OR NOT c.active) AS inactive,
          count(DISTINCT c.id) FILTER (WHERE e.active AND c.active AND b.chunk_id IS NOT NULL)
              AS vectors,
          count(*) FILTER (WHERE e.active AND e.chunk_id IS NULL) AS non_chunk
        FROM kb_evidence e LEFT JOIN kb_chunk c ON c.id=e.chunk_id
        LEFT JOIN kb_embedding b ON b.chunk_id=c.id AND b.model_id=:model
        GROUP BY e.version_id
    )
    SELECT v.id,v.title,v.document_id,v.artifact_id,v.extracted_hash,v.raw_path,
           v.extracted_path,v.final_url,r.source_id,r.status,r.url,v.review_status,d.kind,
           coalesce(passages,0) AS passages,coalesce(inactive,0) AS inactive,
           coalesce(vectors,0) AS vectors,coalesce(non_chunk,0) AS non_chunk
    FROM kb_version v JOIN kb_resource r ON r.id=v.resource_id
    JOIN kb_document d ON d.id=v.document_id LEFT JOIN coverage a ON a.version_id=v.id
    WHERE v.active ORDER BY v.id
""")


def archive_file(path, directory):
    if not path:
        return None
    result = (DATA.parent / path).resolve()
    base = (DATA / directory).resolve()
    if not result.is_relative_to(base) or not result.is_file():
        return None
    return result


@lru_cache(maxsize=None)
def fingerprint(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def classify(row, sources):
    raw = archive_file(row["raw_path"], "raw")
    extracted = archive_file(row["extracted_path"], "extracted")
    digest = fingerprint(raw) if raw else None
    scoped = all(
        in_scope(row[key], sources[row["source_id"]]["scopes"]) for key in ("url", "final_url")
    )
    raw_integrity = bool(raw and raw.stem == digest)
    extraction_integrity = bool(extracted and fingerprint(extracted) == row["extracted_hash"])
    doc = json.loads(extracted.read_bytes()) if extraction_integrity else {}
    characters = len(doc.get("text", "")) + sum(
        len(p.get("text", "")) for p in doc.get("pages", ())
    )
    table_count = len(doc.get("tables", ())) + sum(
        len(p.get("tables", ())) for p in doc.get("pages", ())
    )
    if row["review_status"] == "WITHHELD":
        category = "withheld_by_policy"
    elif not scoped or not extraction_integrity or (raw and not raw_integrity):
        category = "unresolved_provenance"
    elif not raw:
        category = "missing_archived_file"
    elif row["passages"]:
        category = "searchable" if row["vectors"] == row["passages"] else "missing_vectors"
    elif row["non_chunk"]:
        category = "structured_only"
    elif (
        row["source_id"] == "MAHA_FRA"
        or row["kind"] == "xml"
        or row["source_id"] == "MAHA_CET"
        and TABULAR_ADMISSION.search(f"{row['url']} {row['title']}")
    ):
        category = "excluded_from_text_index"
    elif row["inactive"]:
        category = "inactive_passages_review_needed"
    elif characters or table_count:
        category = "extracted_without_passages"
    else:
        category = "empty_extraction_review_needed"
    return {
        **row,
        "category": category,
        "in_official_scope": scoped,
        "raw_sha256": digest,
        "raw_integrity": raw_integrity,
        "extraction_integrity": extraction_integrity,
        "extracted_characters": characters,
        "tables": table_count,
        "extraction_warnings": doc.get("warnings", []),
    }


def apply_passages(engine, reviewed, encoder=None):
    """Accept reviewed excerpts from the archived version named in each entry."""
    sources = configs()
    with engine.begin() as connection:
        # Serialize archive repairs. The regular loader is a separate maintenance operation.
        connection.execute(text("SELECT pg_advisory_xact_lock(hashtext('kb_archive_repair'))"))
        versions = {
            r.id: dict(r._mapping) for r in connection.execute(VERSIONS, {"model": MODEL_ID})
        }
        evidence = {"evidence": {}}
        chunks = {}
        for excerpt in reviewed:
            version = versions[excerpt["version"]]
            audit = classify(version, sources)
            if (
                not audit["in_official_scope"]
                or not audit["raw_integrity"]
                or not audit["extraction_integrity"]
                or audit["raw_sha256"] != excerpt["raw_sha256"]
                or version["review_status"] == "WITHHELD"
                or not excerpt["verification"].strip()
            ):
                raise ValueError(f"Unverified archive provenance for {version['id']}")
            if excerpt.get("extract") == "article_title":
                raw = archive_file(version["raw_path"], "raw")
                if version["kind"] != "html" or raw is None:
                    raise ValueError("Article-title recovery requires archived HTML")
                article = BeautifulSoup(raw.read_bytes(), "html.parser").select_one(
                    "article .entry-title"
                )
                if article is None:
                    raise ValueError("Reviewed article title is absent")
                body = " ".join(article.get_text(" ", strip=True).split())
            else:
                body = excerpt["text"].strip()
            if not 35 <= len(body) <= 1600 or any(
                guard.search(body) for guard in (CANDIDATES, RISK, PERSON_COLUMNS)
            ):
                raise ValueError(f"Unsuitable excerpt for {version['id']}")
            page = excerpt.get("page")
            if page is not None and (type(page) is not int or page < 1):
                raise ValueError("Invalid archived page number")
            if encoder is None:
                encoder = LocalEncoder()
            document = version["document_id"]
            chunk = stable_id(PROCESSING_VERSION, document, body)
            tokens = encoder.token_count(body)
            if tokens > 480:
                raise ValueError("Reviewed excerpt exceeds the chunk token budget")
            chunks[chunk] = {
                "id": chunk,
                "document_id": document,
                "body": body,
                "content_hash": stable_id(body),
                "search_text": search_form(body),
                "processing_version": PROCESSING_VERSION,
                "tokens": tokens,
                "active": True,
            }
            add_evidence(evidence, version["id"], page, excerpt.get("section"), chunk_id=chunk)
        if not chunks:
            return {"chunks_added": [], "vectors_added": [], "evidence_added": []}
        existing = dict(
            connection.execute(
                text("SELECT id, active FROM kb_chunk WHERE id=ANY(:ids)"), {"ids": list(chunks)}
            )
            .tuples()
            .all()
        )
        if not all(existing.values()):
            raise ValueError("An existing inactive passage requires a separate activation review")
        models = table_models(connection)
        new_chunks = [r for key, r in chunks.items() if key not in existing]
        upsert(connection, models["chunk"], new_chunks, ())
        already_embedded = set(
            connection.scalars(
                text(
                    "SELECT chunk_id FROM kb_embedding WHERE model_id=:model AND chunk_id=ANY(:ids)"
                ),
                {"model": MODEL_ID, "ids": list(chunks)},
            )
        )
        missing = [r for key, r in chunks.items() if key not in already_embedded]
        if missing:
            vectors = encoder.encode([row["body"] for row in missing])
            connection.execute(
                text("""
                INSERT INTO kb_embedding (chunk_id,model_id,embedding)
                VALUES (:chunk,:model,CAST(:vector AS vector)) ON CONFLICT DO NOTHING
            """),
                [
                    {"chunk": row["id"], "model": MODEL_ID, "vector": vector_literal(vector)}
                    for row, vector in zip(missing, vectors, strict=True)
                ],
            )
        edges = evidence["evidence"]
        prior_edges = set(
            connection.scalars(
                text("SELECT id FROM kb_evidence WHERE id=ANY(:ids)"), {"ids": list(edges)}
            )
        )
        added_edges = [row for key, row in edges.items() if key not in prior_edges]
        upsert(connection, models["evidence"], added_edges, ())
        return {
            "chunks_added": [row["id"] for row in new_chunks],
            "vectors_added": [row["id"] for row in missing],
            "evidence_added": [row["id"] for row in added_edges],
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--reviewed", type=Path, help="Apply reviewed local excerpts")
    args = parser.parse_args()
    engine = connect()
    try:
        if args.reviewed:
            result = apply_passages(engine, json.loads(args.reviewed.read_bytes()))
        else:
            sources = configs()
            with engine.connect() as connection:
                rows = [
                    classify(dict(row), sources)
                    for row in connection.execute(VERSIONS, {"model": MODEL_ID}).mappings()
                ]
            result = {"counts": dict(Counter(row["category"] for row in rows)), "versions": rows}
        save(args.output, result)
        print(result.get("counts", result))
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()

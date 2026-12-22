"""Prepare a bounded, privacy-screened slice of the retained official archive."""

import re
from collections import Counter, defaultdict
from hashlib import sha256
from math import ceil
from time import monotonic, process_time

import numpy as np
from app.chat.phase7_evaluate import fold
from app.knowledge.disclosure import restricted_passage
from app.knowledge.documentary import Passage
from app.knowledge.embeddings import MODEL_ID
from app.knowledge.regulatory_evidence import RegulatoryScope, verified_fee_rows
from app.knowledge.retrieval import (
    CITATION_SELECT,
    EVIDENCE_JOIN,
    Citation,
    EvidenceResult,
    SearchRequest,
)
from app.knowledge.retrieval_catalogue import VersionCatalogue
from sqlalchemy import text

CAPS = {"MMCOE": 8, "MAHA_CET": 28, "MAHADBT": 26, "NTA_JEE": 28}
SCHEME_TITLE = re.compile(
    r"scheme|yoja?na|scholarship|freeship|reimbursement|shishyavrutti|योजना|शिष्यवृत्ती", re.I
)
BOILERPLATE = re.compile(
    r"citizen charter|user manuals|right to give up|guidelines on undisbursement|"
    r"guidelines for courses not visible|tracking of application|copyright|skip to main content|"
    r"grievance.{0,20}(?:suggestions|complaints)|following things are working",
    re.I,
)
QUERY = text(f"""
    SELECT {CITATION_SELECT}, e.id AS evidence_id, c.id, c.body, c.content_hash,
           v.document_id, d.kind
    FROM kb_evidence e JOIN kb_chunk c ON c.id=e.chunk_id {EVIDENCE_JOIN}
    WHERE e.active AND c.active AND v.active AND v.review_status <> 'WITHHELD'
      AND r.source_id=ANY(:sources)
    ORDER BY r.source_id,v.id,e.page NULLS LAST,e.table_no NULLS LAST,e.row_no NULLS LAST,e.id
""")


def safe_parent(row):
    return bool(row["body"].strip()) and not any(
        restricted_passage(value, row["url"])
        for value in (row["body"], row["title"], row["section"] or "")
    )


def sample_positions(items, limit):
    if len(items) <= limit:
        return items
    return [items[i * (len(items) - 1) // (limit - 1)] for i in range(limit)]


def choose_rows(rows):
    groups, repeats, removed = defaultdict(list), defaultdict(set), Counter()
    for row in rows:
        if not safe_parent(row):
            removed["privacy_or_empty"] += 1
            continue
        repeats[row["source"], fold(row["body"])].add(row["version"])
        groups[row["version"]].append(row)

    selected = []
    for candidates in groups.values():
        unique = {}
        for row in candidates:
            body = fold(row["body"])
            repetitions = len(repeats[row["source"], body])
            if repetitions >= 5 and BOILERPLATE.search(row["body"] + " " + (row["section"] or "")):
                removed["repeated_navigation"] += 1
                continue
            if row["content_hash"] in unique:
                removed["identical_parent_in_version"] += 1
            unique.setdefault(row["content_hash"], row)
        # Round-robin across archival sections, with multiple positions in long sections.
        sections = defaultdict(list)
        for row in unique.values():
            sections[row["section"]].append(row)
        limit = CAPS[candidates[0]["source"]]
        per_section = ceil(limit / max(1, len(sections)))
        pooled = [sample_positions(items, max(2, per_section)) for items in sections.values()]
        ordered = [
            items[i]
            for i in range(max(map(len, pooled), default=0))
            for items in pooled
            if i < len(items)
        ]
        chosen = ordered[:limit]
        if len(chosen) < min(limit, len(unique)):
            chosen_ids = {row["evidence_id"] for row in chosen}
            remaining = [row for row in unique.values() if row["evidence_id"] not in chosen_ids]
            spare = limit - len(chosen)
            chosen.extend(sample_positions(remaining, spare) if spare > 1 else remaining[:1])
        selected.extend(chosen)
    return selected, dict(removed)


def schemes(rows):
    """Resolve an actual archived scheme heading within the same version."""
    versions = defaultdict(Counter)
    for row in rows:
        section = row["section"] or ""
        if (
            row["source"] == "MAHADBT"
            and "SchemeData" in row["url"]
            and 12 <= len(section) <= 200
            and SCHEME_TITLE.search(section)
            and safe_parent(row)
        ):
            versions[row["version"]][section] += 1
    found = {}
    for version, counts in versions.items():
        ranked = sorted(counts, key=lambda heading: (-counts[heading], -len(heading), heading))
        # Multiple equally supported labels can denote competing schemes on a listing page.
        if len(ranked) == 1 or counts[ranked[0]] > counts[ranked[1]]:
            found[version] = ranked[0]
    return found


def passage_units(parent):
    """Keep table rows whole and overlap long prose at nearby physical line boundaries."""
    body = parent.content
    tokens = list(re.finditer(r"\S+", body))
    if parent.citations[0].table_no is not None or len(tokens) <= 95:
        return [Passage(parent, 0, len(body))]
    units = []
    start = 0
    while start < len(tokens):
        stop = min(start + 95, len(tokens))
        for i in range(min(stop - 1, len(tokens) - 2), max(start + 66, stop - 14), -1):
            if (
                tokens[i][0].endswith((".", ";", "।"))
                or "\n" in body[tokens[i].end() : tokens[i + 1].start()]
            ):
                stop = i + 1
                break
        units.append(Passage(parent, tokens[start].start(), tokens[stop - 1].end()))
        if stop == len(tokens):
            break
        start = stop - 28
    return units


def context(row, scheme, passage):
    fields = [
        ("Authority", row["source"].replace("_", " ")),
        ("Title", row["title"] if row["title"].casefold() != "schemedata" else None),
        ("Scheme", scheme if scheme != row["section"] else None),
        ("Academic year", row["academic_year"]),
        ("Examination year", row["examination_year"]),
        ("Section", row["section"] if row["section"] != row["title"] else None),
    ]
    known = "\n".join(f"{name}: {str(value)[:200]}" for name, value in fields if value)
    return f"{known}\nPassage: {passage.quote}"


def archive(engine, *, include_stored_vectors=True):
    started, cpu = monotonic(), process_time()
    with engine.connect() as conn, conn.begin():
        conn.execute(text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY"))
        conn.execute(text("SET LOCAL statement_timeout='2s'"))
        rows = conn.execute(QUERY, {"sources": list(CAPS)}).mappings().all()
        parents, removed = choose_rows(rows)
        versions = schemes(rows)
        vectors = None
        if include_stored_vectors:
            chunks = sorted({row["id"] for row in parents})
            vectors = dict(
                conn.execute(
                    text("""
            SELECT chunk_id,embedding::text FROM kb_embedding
            WHERE model_id=:model AND chunk_id=ANY(:ids)
        """),
                    {"model": MODEL_ID, "ids": chunks},
                ).all()
            )
        fees = verified_fee_rows(
            conn, RegulatoryScope((), None), SearchRequest(query="FRA reports")
        )

    counts, labels = Counter(), {}
    originals, enriched, originals_vectors = [], [], []
    spans = sha256()
    for row in parents:
        citation = Citation.model_validate(row)
        evidence = EvidenceResult(
            id=row["id"],
            content=row["body"],
            type="chunk",
            verification=row["review_status"],
            academic_year=row["academic_year"],
            citations=[citation],
            record={"document_id": row["document_id"]},
        )
        original = Passage(evidence, 0, len(row["body"]))
        if vectors is not None:
            raw_vector = np.fromstring(vectors[row["id"]][1:-1], dtype=np.float32, sep=",")
            originals_vectors.append(raw_vector)
        originals.append(original)
        counts[row["source"]] += 1
        label = labels.setdefault(
            row["version"],
            dict(
                id=row["version"],
                url=row["url"],
                title=row["title"],
                authority=row["source"],
                academic_year=row["academic_year"],
                headings=set(),
                passages=0,
            ),
        )
        if row["section"]:
            label["headings"].add(row["section"])
        label["passages"] += 1
        for passage in passage_units(evidence):
            if restricted_passage(passage.quote, row["url"]):
                raise ValueError("A disallowed child escaped the parent privacy screen")
            searchable = context(row, versions.get(row["version"]), passage)
            spans.update(f"{row['evidence_id']}:{passage.key}:{searchable}\n".encode())
            enriched.append((passage, searchable))
    raw = np.stack(originals_vectors) if vectors is not None else None
    if raw is not None and (raw.shape[1] != 384 or not np.isfinite(raw).all()):
        raise ValueError("Incompatible stored E5 vectors")
    for row in labels.values():
        row["headings"] = sorted(row["headings"])
    metadata = {
        "schema": "stage3c-archive-section-v1",
        "caps_per_version": CAPS,
        "parents": len(parents),
        "versions": len(labels),
        "by_authority": dict(counts),
        "removed": removed,
        "original_vector_bytes": raw.nbytes if raw is not None else None,
        "scheme_headings": len(versions),
        "derived_units": len(enriched),
        "sha256": spans.hexdigest(),
        "fee_versions": len(fees.documents),
        "build_seconds": round(monotonic() - started, 3),
        "cpu_seconds": round(process_time() - cpu, 3),
    }
    return (
        metadata,
        [row["evidence_id"] for row in parents],
        VersionCatalogue(list(labels.values())),
        originals,
        raw,
        enriched,
        fees,
    )

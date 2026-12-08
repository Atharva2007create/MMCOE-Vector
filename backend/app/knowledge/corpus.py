"""Deterministic, local-only preparation of admissible Phase 1 evidence."""

import json
import re
import unicodedata
from collections import Counter
from datetime import date

from app.ingestion.__main__ import (
    CONFIG,
    DATA,
    asset_path,
    configs,
    digest,
    intact,
    inventory,
    read_json,
)
from app.ingestion.access import CANDIDATES, in_scope
from app.ingestion.coverage import EXPECTED
from app.ingestion.extract import YEAR
from app.ingestion.quarantine import exclusion_reason

from .common import PROCESSING_VERSION, search_form, stable_id

CHUNK_TOKENS = 380
SPACE = re.compile(r"[^\S\n]+")
NOISE = re.compile(
    r"^(?:skip to (?:main )?content|home|search|click here|view more|read more|download|back to top|all rights reserved\.?|[\W_]+)$",
    re.I,
)
RISK = re.compile(
    r"\b(?:enrol+ment|eligibility|prn|roll|student registration) (?:no\.?|number)\s*[:|]?\s*\d{5,}\b|\b[\w.+-]+@(?!mmcoe\.edu\.in\b|mahacet\.org\b|nta\.ac\.in\b|gov\.in\b)[\w.-]+\.[a-z]{2,}\b",
    re.I,
)
ROSTER = re.compile(
    r"student.{0,30}(?:list|record|details)|list of.{0,30}(?:students|candidates)|(?:provisional|final).{0,30}(?:merit|allotment).{0,10}list",
    re.I,
)
TABULAR_ADMISSION = re.compile(r"cut.?off|seat.?matrix|vacanc|seat distribution", re.I)
PERSON_COLUMNS = re.compile(
    r"\b(?:names? of (?:the )?(?:students?|candidates?|trainees?|interns?)|student name|candidate name|roll no\.|enrollment no\.|university roll)\b",
    re.I,
)
OUT_OF_SCOPE = re.compile(
    r"(?:\bB\.?Ed\b|\bM\.?Ed\b|\bASLP\b|psychology|\bart[_ -]info|\bB\.?P\.?Ed\b|\bM\.?P\.?Ed\b|\bLL\.?B\b|\bBHMS\b|\bBAMS\b|\bMBBS\b)",
    re.I,
)
MMCOE_PERSON_PAGES = re.compile(
    r"/departments/[^/]+/(?:placement|student-achievements)(?:/|$)|/[^/]*student[-_]internships?[^/]*\.pdf$",
    re.I,
)


def normalise(value: str) -> str:
    value = unicodedata.normalize("NFC", value.replace("\r\n", "\n").replace("\r", "\n"))
    value = "".join(c for c in value if unicodedata.category(c) != "Cc" or c in "\n\t")
    return "\n".join(SPACE.sub(" ", line).strip() for line in value.splitlines()).strip()


def academic_year(value: str | None) -> str | None:
    match = YEAR.fullmatch(value.strip()) if value else None
    if not match:
        return None
    start, finish = match.groups()
    expected = int(start) + 1
    if int(finish) != (expected if len(finish) == 4 else expected % 100):
        return None
    return f"{start}-{expected % 100:02}"


def iso_date(value):
    try:
        return date.fromisoformat(value).isoformat() if value else None
    except ValueError:
        return None


def cells(row):
    return [
        normalise(str(cell.get("value", "") if isinstance(cell, dict) else cell or ""))
        for cell in row["cells"]
    ]


def surfaces(document):
    return document["pages"] or [
        {"page": None, "text": document["text"], "tables": document["tables"]}
    ]


def bounded_blocks(lines, count):
    block = []
    estimated = 0
    for line in lines:
        line_tokens = count(line)
        if line_tokens > CHUNK_TOKENS:
            if block:
                yield "\n".join(block)
                block = []
                estimated = 0
            # PDF extractors occasionally emit an entire paragraph as one line.
            # Segment on words, retaining complete Devanagari grapheme sequences.
            for word in line.split():
                if count(word) > CHUNK_TOKENS:
                    continue
                if block and count(" ".join([*block, word])) > CHUNK_TOKENS:
                    yield " ".join(block)
                    block = []
                block.append(word)
            if block:
                yield " ".join(block)
                block = []
            continue
        # Separate line token counts conservatively include the model's wrapper tokens.
        if (
            block
            and estimated + line_tokens > CHUNK_TOKENS
            and count("\n".join([*block, line])) > CHUNK_TOKENS
        ):
            yield "\n".join(block)
            block = []
            estimated = 0
        block.append(line)
        estimated += line_tokens
    if block:
        yield "\n".join(block)


def segments(document, count):
    headings = {normalise(value) for value in document["headings"] if value}
    for surface in surfaces(document):
        page = surface["page"]
        section = None
        lines = []
        for line in normalise(surface["text"]).splitlines():
            if (
                not line
                or NOISE.fullmatch(line)
                or RISK.search(line)
                or PERSON_COLUMNS.search(line)
            ):
                continue
            if line in headings:
                for body in bounded_blocks(lines, count):
                    yield page, section, None, None, body
                section, lines = line, []
            else:
                lines.append(line)
        for body in bounded_blocks(lines, count):
            yield page, section, None, None, body
        for table in surface["tables"]:
            rows = table["rows"]
            if len(rows) < 2:
                continue
            header = cells(rows[0])
            # Merged or ambiguous headers remain available as raw evidence for review.
            if (
                not all(header)
                or len(set(header)) != len(header)
                or not all(re.search(r"[^\W\d_]", value) for value in header)
                or any(PERSON_COLUMNS.search(value) for value in header)
            ):
                continue
            if isinstance(rows[0]["cells"][0], dict) and not all(
                cell.get("header")
                and cell.get("colspan", "1") == "1"
                and cell.get("rowspan", "1") == "1"
                for cell in rows[0]["cells"]
            ):
                continue
            for row in rows[1:]:
                values = cells(row)
                if len(values) != len(header):
                    continue
                body = "; ".join(
                    f"{label}: {value}"
                    for label, value in zip(header, values, strict=True)
                    if value
                )
                if body and count(body) <= CHUNK_TOKENS and not RISK.search(body):
                    yield page, None, table["table"], row["row"], body


def build_corpus(count, limit: int | None = None, import_records=None):
    sources = configs()
    taxonomy = read_json(CONFIG / "coverage.json")
    classifiers = [
        (cat["id"], EXPECTED[int(cat["domain"][-2:]) - 1], re.compile(cat["probe"], re.I))
        for cat in taxonomy["categories"]
    ]
    result = {
        key: {}
        for key in (
            "source",
            "resource",
            "document",
            "version",
            "chunk",
            "evidence",
            "fact",
            "issue",
            "domain",
            "category",
            "chunk_category",
        )
    }
    for domain in taxonomy["domains"]:
        result["domain"][domain["id"]] = {"id": domain["id"], "name": domain["name"]}
    for cat in taxonomy["categories"]:
        result["category"][cat["id"]] = {
            "id": cat["id"],
            "domain_id": cat["domain"],
            "name": cat["name"],
        }
    for kind, report, key in (
        ("gap", "missing-information.json", "gaps"),
        ("discrepancy", "discrepancies.json", "comparisons"),
    ):
        for issue in read_json(DATA / "reports" / report)[key]:
            identifier = stable_id(kind, issue)
            result["issue"][identifier] = {"id": identifier, "kind": kind, "details": issue}
    decisions = Counter()
    active_count = 0
    for source_id, source in sources.items():
        result["source"][source_id] = {
            "id": source_id,
            "name": source["name"],
            "url": source["url"],
        }
        source_count = 0
        for url, resource in sorted(inventory(source_id).items()):
            resource_id = resource["resource_id"]
            reason = exclusion_reason(resource)
            if (reason and reason.startswith("privacy")) or (
                source_id == "MMCOE" and MMCOE_PERSON_PAGES.search(url)
            ):
                decisions["excluded_privacy_resource"] += 1
                continue
            result["resource"][resource_id] = {
                "id": resource_id,
                "source_id": source_id,
                "url": url,
                "status": resource["status"],
            }
            if reason or resource["status"] != "collected" or not resource["versions"]:
                decisions["not_in_active_handover"] += 1
                continue
            if limit is not None and source_count >= limit:
                continue
            source_count += 1
            previous_id = None
            for idx, raw in enumerate(resource["versions"]):
                if not intact(raw) or not in_scope(raw["final_url"], source["scopes"]):
                    raise ValueError(f"invalid active handover reference {resource_id}:{idx}")
                extracted = asset_path(raw["extracted_path"], "extracted")
                payload = extracted.read_bytes()
                doc = json.loads(payload)
                if any(
                    doc["provenance"].get(k) != raw.get(k)
                    for k in ("artifact_id", "source_url", "resource_id", "final_url", "source_id")
                ):
                    raise ValueError(f"mismatched extracted provenance {resource_id}:{idx}")
                year = academic_year(raw["academic_year"])
                version_id = stable_id(resource_id, raw["artifact_id"])
                title = (
                    normalise(raw["document_title"] or resource["discovery_label"])
                    or url.rsplit("/", 1)[-1]
                    or source["name"]
                )
                searchable = [doc["text"], doc["headings"], doc["tables"], doc["pages"]]
                representation = json.dumps(searchable, ensure_ascii=False, sort_keys=True)
                if (
                    CANDIDATES.search(representation)
                    or ROSTER.search(title)
                    or len(PERSON_COLUMNS.findall(representation)) >= 4
                ):
                    decisions["withheld_privacy"] += 1
                    continue
                if source_id == "MAHA_CET" and OUT_OF_SCOPE.search(f"{url} {title}"):
                    decisions["excluded_out_of_scope"] += 1
                    continue
                canonical_hash = (
                    stable_id(searchable)
                    if doc["text"] or doc["tables"] or doc["pages"]
                    else raw["artifact_id"]
                )
                document_id = stable_id(
                    canonical_hash, year, raw.get("examination_year"), raw["kind"]
                )
                active = idx == len(resource["versions"]) - 1
                result["document"][document_id] = {
                    "id": document_id,
                    "canonical_hash": canonical_hash,
                    "academic_year": year,
                    "kind": raw["kind"],
                }
                result["version"][version_id] = {
                    "id": version_id,
                    "resource_id": resource_id,
                    "document_id": document_id,
                    "previous_id": previous_id,
                    "artifact_id": raw["artifact_id"],
                    "extracted_hash": digest(payload),
                    "extracted_path": raw["extracted_path"],
                    "raw_path": raw["raw_path"],
                    "final_url": raw["final_url"],
                    "title": title,
                    "language": raw["language"],
                    "academic_year": year,
                    "examination_year": raw.get("examination_year"),
                    "published_on": iso_date(raw["publication_date"]),
                    "effective_on": iso_date(raw["effective_date"]),
                    "retrieved_at": raw["retrieved_at"],
                    "active": active,
                    "review_status": "PARTIALLY_VERIFIED"
                    if raw["extraction_status"] == "partial"
                    else "UNVERIFIED",
                }
                previous_id = version_id
                if not active:
                    decisions["historical"] += 1
                    continue
                active_count += 1
                if import_records:
                    import_records(result, version_id, raw, doc)
                if (
                    raw["kind"] == "xml"
                    or source_id == "MAHA_FRA"
                    or (source_id == "MAHA_CET" and TABULAR_ADMISSION.search(f"{url} {title}"))
                ):
                    decisions["metadata_or_structured_only"] += 1
                    continue
                added = 0
                for page, section, table_no, row_no, body in segments(doc, count):
                    if (
                        len(body) < 35
                        or CANDIDATES.search(body)
                        or RISK.search(body)
                        or PERSON_COLUMNS.search(body)
                    ):
                        continue
                    chunk_id = stable_id(PROCESSING_VERSION, document_id, body)
                    result["chunk"][chunk_id] = {
                        "id": chunk_id,
                        "document_id": document_id,
                        "content_hash": stable_id(body),
                        "body": body,
                        "search_text": search_form(body),
                        "processing_version": PROCESSING_VERSION,
                        "active": True,
                        "tokens": count(body),
                    }
                    add_evidence(result, version_id, page, section, table_no, row_no, chunk_id)
                    for category, expected, probe in classifiers:
                        if source_id in expected and probe.search(
                            f"{title}\n{section or ''}\n{body}"
                        ):
                            result["chunk_category"][chunk_id, category] = {
                                "chunk_id": chunk_id,
                                "category_id": category,
                            }
                    added += 1
                decisions["text_indexable" if added else "no_safe_text"] += 1
    return result, {
        "active_versions": active_count,
        "decisions": dict(decisions),
        "counts": {key: len(rows) for key, rows in result.items()},
    }


def add_evidence(
    result, version_id, page=None, section=None, table_no=None, row_no=None, chunk_id=None
):
    identifier = stable_id(version_id, page, section, table_no, row_no, chunk_id)
    result["evidence"][identifier] = {
        "id": identifier,
        "version_id": version_id,
        "chunk_id": chunk_id,
        "page": page,
        "section": section,
        "table_no": table_no,
        "row_no": row_no,
        "active": True,
    }
    return identifier


def audit_snapshot(data):
    """Recheck privacy and citations before a snapshot becomes searchable."""
    quarantine = DATA / "reports" / "quarantine"
    excluded_files = {path.name for path in quarantine.rglob("*") if path.is_file()}
    versions = data["version"]
    chunks = data["chunk"]
    evidence = data["evidence"]
    sources = configs()
    linked_chunks = set()
    verified_paths = set()
    for version in versions.values():
        resource = data["resource"][version["resource_id"]]
        url = resource["url"]
        if MMCOE_PERSON_PAGES.search(url) or not in_scope(
            url, sources[resource["source_id"]]["scopes"]
        ):
            raise ValueError("prepared version contains an ineligible source")
        for field, directory in (("raw_path", "raw"), ("extracted_path", "extracted")):
            path = version[field]
            if not path:
                continue
            parent = (
                "reports/scan-review" if resource["status"] == "verified_supplement" else directory
            )
            asset = asset_path(path, parent)
            if asset.name in excluded_files or not asset.is_file():
                raise ValueError("prepared version references missing or excluded evidence")
            key = (path, version["extracted_hash"] if field == "extracted_path" else None)
            if (
                key not in verified_paths
                and field == "extracted_path"
                and digest(asset.read_bytes()) != version["extracted_hash"]
            ):
                raise ValueError("prepared snapshot evidence changed; prepare it again")
            verified_paths.add(key)
    for item in evidence.values():
        version = versions[item["version_id"]]
        if not version["active"]:
            raise ValueError("active citation points to an inactive version")
        if item["chunk_id"]:
            chunk = chunks[item["chunk_id"]]
            if chunk["document_id"] != version["document_id"]:
                raise ValueError("chunk citation points to a different document")
            linked_chunks.add(item["chunk_id"])
    if linked_chunks != chunks.keys():
        raise ValueError("searchable chunk is missing its source citation")
    for chunk in chunks.values():
        body = chunk["body"]
        if (
            chunk["content_hash"] != stable_id(body)
            or CANDIDATES.search(body)
            or RISK.search(body)
            or PERSON_COLUMNS.search(body)
            or not 1 <= chunk["tokens"] <= CHUNK_TOKENS
        ):
            raise ValueError("prepared chunk failed content or privacy validation")
    for fact in data["fact"].values():
        if fact["evidence_id"] not in evidence:
            raise ValueError("structured fact is missing its source citation")
    return {
        "checks": "passed",
        "versions": len(versions),
        "cited_chunks": len(linked_chunks),
        "evidence_references": len(evidence),
        "facts": len(data["fact"]),
        "quarantine_matches": 0,
    }

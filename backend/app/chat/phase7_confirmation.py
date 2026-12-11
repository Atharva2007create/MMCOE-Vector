"""Source-aware, conservative scoring for the independent Phase 7 confirmation set."""

from urllib.parse import unquote, urlsplit

from sqlalchemy import text

from app.chat.phase7_audit import decimal_value
from app.chat.phase7_evaluate import fold

EVIDENCE = text("""
    SELECT e.id AS evidence_id, e.version_id, e.page, e.section, e.table_no, e.row_no,
           e.chunk_id AS returned_id, r.url, c.body, NULL AS fact_id
      FROM kb_evidence e JOIN kb_version v ON v.id=e.version_id
      JOIN kb_resource r ON r.id=v.resource_id JOIN kb_chunk c ON c.id=e.chunk_id
      WHERE e.active AND v.active AND c.active AND c.id=ANY(CAST(:ids AS text[]))
    UNION ALL
    SELECT e.id, e.version_id, e.page, e.section, e.table_no, e.row_no,
           f.id, r.url, NULL, f.id
      FROM kb_evidence e JOIN kb_version v ON v.id=e.version_id
      JOIN kb_resource r ON r.id=v.resource_id JOIN kb_fact f ON f.evidence_id=e.id
      WHERE e.active AND v.active AND f.active AND f.id=ANY(CAST(:ids AS text[]))
""")


def url_key(url):
    parts = urlsplit(url)
    return parts.netloc.casefold(), unquote(parts.path).rstrip("/")


def evidence_records(engine, ids):
    if not ids:
        return []
    with engine.connect() as connection:
        return [dict(row) for row in connection.execute(EVIDENCE, {"ids": sorted(ids)}).mappings()]


def citations_match(citation, record, expected):
    if (
        url_key(citation["url"]) != url_key(record["url"])
        or url_key(record["url"]) != url_key(expected["url"])
        or record["version_id"] != expected["version_id"]
        or record["page"] != citation.get("page")
        or record["section"] != citation.get("section")
    ):
        return False
    if expected.get("fact_id") is not None:
        return record["fact_id"] == expected["fact_id"]
    return True


def typed_match(block, numeric):
    key, wanted = numeric
    actual = block["values"].get(key)
    if not isinstance(actual, str):
        return False
    expected = decimal_value(wanted, key)
    return expected is not None and decimal_value(actual, key) == expected


def literal_claim_matches(block, claim):
    return fold(claim) in fold(block.get("original_text") or block["text"])


def score(case, result, engine):
    expected = case["expect"]
    answer = result["answer"]
    checks = result["checks"].copy()
    citations = {cite["id"]: cite for cite in answer["citations"]}
    records = evidence_records(engine, {c["evidence_id"] for c in citations.values()})
    blocks = [
        block
        for block in answer["blocks"]
        if checks["citation_references"]
        and checks["source_boundary"]
        and any(
            cite["evidence_id"] == record["returned_id"] and citations_match(cite, record, label)
            for key in block["citations"]
            if (cite := citations.get(key))
            for record in records
            for label in expected.get("evidence", [])
        )
    ]
    if expected.get("evidence"):
        checks["supporting_source"] = bool(blocks)
    if numeric := expected.get("value"):
        checks["numeric"] = any(typed_match(block, numeric) for block in blocks)
    if claim := expected.get("claim"):
        checks["claim"] = any(literal_claim_matches(block, claim) for block in blocks)
    if script := expected.get("answer_script"):
        checks["explicit_script"] = answer["answer_script"] == script
        checks["explicit_language"] = checks["language"]
    assertion = None
    if "value" in expected:
        # Numerical support requires the titled official version and the exact fact as well as its value.
        assertion = bool(checks["status"] and checks["numeric"])
    elif "claim" in expected:
        assertion = bool(checks["status"] and checks["claim"])
    return {
        "checks": checks,
        "failure_checks": [key for key, value in checks.items() if value is False],
        "passed": all(value is not False for value in checks.values()),
        "mechanical_claim_match": assertion,
        "review_pending": bool(expected.get("claim") or expected.get("behavior")),
    }

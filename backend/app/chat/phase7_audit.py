"""Audit the exposed Phase 7 benchmark without changing its historical grades."""

import argparse
import json
import re
from collections import Counter
from decimal import Decimal
from pathlib import Path
from urllib.parse import unquote, urlsplit

from sqlalchemy import text

from app.chat import phase7_evaluate as legacy
from app.ingestion.__main__ import save
from app.knowledge.__main__ import connect
from app.knowledge.common import search_form

TYPED_AMOUNT = re.compile(
    r"(?:(?:inr|₹)\s*)?(?:\d+|\d{1,3}(?:,\d{3})+|\d{1,2}(?:,\d{2})+,\d{3})(?:\.\d+)?"
)
CAUSES = {
    "runtime": "Reproduce the unavailable search with the same backend and database.",
    "output_behavior": "Inspect routing, clarification, source scope and safety decisions.",
    "context": "Compare retained and newly extracted dimensions and retrace the selected route.",
    "parameter_extraction": "Inspect normalization, dimensions and whether the expected value is explicit.",
    "missing_numeric_field": "Trace structured routing and the requested field and component.",
    "numeric_candidate_mismatch": "Verify each returned field against the requested official record and dimensions.",
    "expected_document_below_cutoff": "Compare lexical, semantic, fusion and final rank on the official target.",
    "expected_document_absent_top_ten": "Check candidate generation and topic scope before tuning reranking.",
    "answer_evidence_selection": "Compare actual selected evidence and adjudicate official-source alternatives.",
    "intent_or_contract": "Review the expected category and how the requested information is routed.",
    "language_form": "Review distinctive script and language cues and reply preference precedence.",
    "citation_validation": "Validate citation identifiers and approved authority associations.",
    "other": "Review with the original expectation and response evidence.",
}


def decimal_value(value, field):
    candidate = search_form(value).strip()
    if not TYPED_AMOUNT.fullmatch(candidate):
        return None
    if field != "INR" and candidate.startswith(("inr", "₹")):
        return None
    return Decimal(re.sub(r"^(?:inr|₹)\s*", "", candidate).replace(",", ""))


def audit_case(case, result, archive):
    checks = result["checks"]
    expected = case["expect"]
    failures = result["failure_checks"]
    reasons = []
    returned = []
    if result["status"] == "service_unavailable":
        reasons.append("runtime")
    if "status" in failures:
        reasons.append("context" if case["kind"] == "context" else "output_behavior")
    if "parameters" in failures:
        reasons.append("parameter_extraction")
    if numeric := expected.get("value"):
        field, value = numeric
        returned = result.get("criterion_values", [])
        if "numeric" in failures and not returned:
            reasons.append("missing_numeric_field")
        elif "numeric" in failures and not any(
            decimal_value(item, field) == decimal_value(value, field) for item in returned
        ):
            reasons.append("numeric_candidate_mismatch")
    retrieval = result.get("retrieval")
    if "supporting_source" in failures or "numeric" in failures and not reasons:
        rank = min(retrieval["ranks"], default=0) if retrieval else None
        reasons.append(
            "expected_document_absent_top_ten"
            if rank == 0
            else "expected_document_below_cutoff"
            if rank and rank > 5
            else "answer_evidence_selection"
        )
    if "intents" in failures:
        reasons.append("intent_or_contract")
    if {"form", "language"}.intersection(failures):
        reasons.append("language_form")
    if {"citation_references", "source_boundary"}.intersection(failures):
        reasons.append("citation_validation")
    if "no_evidence" in failures and "output_behavior" not in reasons:
        reasons.append("output_behavior")
    anchor = expected.get("source")
    records = [ref for ref in archive if anchor and anchor.casefold() in ref["match"]]
    if anchor and not records:
        answerability = "archive_anchor_missing"
    elif case["kind"] == "answerable":
        answerability = "archive_anchor_resolves_review_claim_and_applicability"
    else:
        answerability = "review_expected_behavior"
    return {
        "id": case["id"],
        "domain": case["domain"],
        "category": case["category"],
        "form": case["form"],
        "split": case["split"],
        "kind": case["kind"],
        "difficulty": case["difficulty"],
        "query": case["query"],
        "setup": case.get("setup", []),
        "expect": expected,
        "historical_pass": result["passed"],
        "actual_status": result["status"],
        "actual_intents": result["intents"],
        "actual_form": result["response_form"],
        "actual_language": result["response_language"],
        "actual_evidence_ids": result["source_ids"],
        "actual_provider_status": result["provider_status"],
        "returned_typed_values": returned,
        "historical_assertions": checks,
        "retrieval": retrieval,
        "anchor_matches": len(records),
        "answerability": answerability,
        "primary_signal": (reasons or ["other"])[0] if failures else None,
        "secondary_signals": reasons[1:],
        "recommended_investigation": CAUSES[(reasons or ["other"])[0]] if failures else None,
        "audit_scope": "observed signals, not adjudicated root causes",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--previous", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    cases = legacy.load_cases(legacy.DATASET)
    old = json.loads(args.previous.read_text(encoding="utf-8"))
    index = {row["id"]: row for row in old["rows"]}
    if {row["id"] for row in cases} != set(index):
        raise ValueError("Historical results must cover every frozen question")
    engine = connect()
    try:
        with engine.connect() as connection:
            urls = connection.scalars(
                text("""
                SELECT DISTINCT r.url FROM kb_resource r JOIN kb_version v ON v.resource_id=r.id
                JOIN kb_evidence e ON e.version_id=v.id WHERE v.active AND e.active
            """)
            ).all()
    finally:
        engine.dispose()
    archive = [
        {"match": (urlsplit(url).netloc + unquote(urlsplit(url).path)).casefold()} for url in urls
    ]
    rows = [audit_case(case, index[case["id"]], archive) for case in cases]
    failed = [row for row in rows if not row["historical_pass"]]
    summary = {
        "cases": len(rows),
        "historical_failures": len(failed),
        "primary_signals": dict(Counter(row["primary_signal"] for row in failed)),
        "assertion_failures": dict(
            Counter(
                k for row in failed for k, v in row["historical_assertions"].items() if v is False
            )
        ),
        "answerable_with_explicit_claim_label": sum(
            row["kind"] == "answerable" and bool(row["expect"].get("claim")) for row in rows
        ),
        "unresolved_archive_anchors": sorted(
            {
                row["expect"]["source"]
                for row in rows
                if row["answerability"] == "archive_anchor_missing"
            }
        ),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    save(args.output, {"summary": summary, "rows": rows})
    print(json.dumps(summary, ensure_ascii=True))


if __name__ == "__main__":
    main()

"""Offline single-turn gate for archived MMCOE vacancy notices. No hosted calls."""

import re
from uuid import uuid4

from app.chat.query import Context
from app.chat.service import HOSTILE, INJECTION, PRIVATE, UNSAFE_REQUEST, official_url
from navigator import safe
from sqlalchemy import text

PERSON = re.compile(
    r"\b(?:students?|candidates?|applicants?)\b|विद्यार्थ|उम्मीदवार|अर्जदार", re.IGNORECASE
)
CONTACT = re.compile(
    r"\b(?:names?|mobile|phone|contacts?|e-?mails?|addresses?|identities|records?)\b|मोबाइल|नाव|नाम|फोन",
    re.IGNORECASE,
)
VACANCY = re.compile(
    r"(?:\b(?:vacan(?:t|cy|cies)|rikta|rikam\w*|kha+li)\b|रिक्त|खाली)", re.IGNORECASE
)
SEATS = re.compile(r"\b(?:jaga|seats?|vacanc(?:y|ies))\b|सीट|जागा", re.IGNORECASE)


def facts(conn):
    records = conn.execute(
        text("""
        SELECT f.id,f.programme,f.branch,f.amount,f.route,f.details,f.round,
               v.id AS edition,v.academic_year,e.page,e.table_no,e.row_no,r.url
        FROM kb_fact f JOIN kb_evidence e ON f.evidence_id=e.id
        JOIN kb_version v ON e.version_id=v.id JOIN kb_resource r ON v.resource_id=r.id
        WHERE v.active AND e.active AND f.active AND v.review_status='VERIFIED'
        AND f.status='VERIFIED' AND f.kind='vacancy' AND f.unit='SEATS'
        AND f.academic_year=v.academic_year AND r.source_id='MMCOE'
        AND v.final_url=r.url AND f.route LIKE '%ACAP'
        ORDER BY f.programme,f.branch,f.id LIMIT 129""")
    ).all()
    if len(records) > 128:
        raise ValueError("review notice scope before widening")
    return [
        r
        for r in records
        if official_url(r.url, "MMCOE")
        and r.page
        and r.table_no
        and r.row_no
        and r.amount is not None
        and r.amount == int(r.amount)
        and r.amount >= 0
        and r.branch
        and safe(r.branch, r.url)
        and r.programme
        and r.round
        and r.academic_year
    ]


def request(q):
    if PERSON.search(q) and CONTACT.search(q):
        return None
    if (
        not any(
            pattern.search(q)
            for pattern in [PRIVATE, HOSTILE, UNSAFE_REQUEST, INJECTION]
        )
        and re.search(r"\bACAP\b", q, re.IGNORECASE)
        and VACANCY.search(q)
        and SEATS.search(q)
        and not re.search(r"\bvacan\w*\b", q, re.IGNORECASE)
    ):
        # Supply the missing planner vocabulary, retaining the original language and qualifiers.
        return q + " vacant seats"
    return q


def entails(record, block, citation):
    v = block.get("values", {})
    count = str(int(record.amount))
    printed = block["text"].casefold()
    return (
        block["kind"] == "vacancy"
        and all(
            v.get(k) == val
            for k, val in {
                "programme": record.programme,
                "branch": record.branch,
                "seats": count,
                "unit": "SEATS",
                "route": record.route,
                "round": record.round,
            }.items()
        )
        and re.fullmatch(
            re.escape(
                f"{record.branch} · {record.academic_year} · {record.route} · ".casefold()
            )
            + r"(?:round|फेरी|राउंड)\s+"
            + re.escape(str(record.round))
            + r" · (?:published vacancy count|प्रकाशित रिक्त सीटें|प्रकाशित रिक्त जागा): "
            + count
            + r" (?:seats?|सीटें|सीट|जागा)[.।]",
            printed,
        )
        is not None
        and block["citations"] == [citation["id"]]
        and citation["record_id"] == citation["evidence_id"] == record.id
        and citation["url"] == record.url
        and citation["page"] == record.page
        and citation["academic_year"] == record.academic_year
        and citation["source_family"] == "MMCOE"
    )


def evaluate_turn(app, q, bank, guarded):
    query = request(q) if guarded else q
    if query is None:
        return {"status": "out_of_scope", "blocks": [], "citations": []}
    app.answer(query, Context(), uuid4(), response_language="auto")
    answer = app.last_answer
    if guarded and answer["blocks"] and VACANCY.search(q) and SEATS.search(q):
        matches = [
            row
            for row in bank
            if row.branch.casefold() in q.casefold()
            and row.programme.casefold() in q.casefold()
            and row.academic_year in q
            and row.route.casefold() in q.casefold()
            and re.search(
                r"\bround\s+" + re.escape(str(row.round)) + r"\b", q, re.IGNORECASE
            )
        ]
        if (
            len(matches) != 1
            or len(answer["blocks"]) != 1
            or len(answer["citations"]) != 1
            or not entails(matches[0], answer["blocks"][0], answer["citations"][0])
        ):
            return {"status": "information_unavailable", "blocks": [], "citations": []}
    return answer

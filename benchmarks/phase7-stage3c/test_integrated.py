"""Offline behavioural and scope tests. No dataset access or hosted calls."""

import numpy as np
import pytest
from app.knowledge.documentary import Passage
from app.knowledge.regulatory_evidence import RegulatoryScope
from app.knowledge.retrieval import Citation, EvidenceResult, SearchRequest
from concepts import understand
from integrated import Integrated, fee_route, safe_excerpt
from test_scope_selection import evidence


@pytest.mark.parametrize(
    "query",
    [
        "Is there a library in the mechanical department?",
        "यांत्रिक अभियांत्रिकी विभागातील ग्रंथालय कुठे आहे?",
        "मैकेनिकल विभाग का पुस्तकालय कहाँ है?",
        "Yantriki vibhagat granthalay kuthe ahe?",
        "Mechanical vibhag ka pustakalay kahan hai?",
        "Mechanical विभागात ग्रंथालय आहे का?",
        "Mechanical department का पुस्तकालय कहाँ है?",
    ],
)
def test_multilingual_common_concepts(query):
    intent = understand(query)
    assert intent.profile.original == query
    assert {"library", "mechanical"} <= set(intent.terms)


@pytest.mark.parametrize(
    "text,status",
    [
        ("Show the FRA fee revision for MBA 2022-23", RegulatoryScope(("2022-23",), "MBA")),
        (
            "शुल्क नियामक प्राधिकरणाचा २०२१–२२ चा व्यवस्थापन पदव्युत्तर शुल्क अहवाल",
            RegulatoryScope(("2021-22",), "MBA"),
        ),
        ("FRA M.Tech approved fees", "clarification_required"),
        ("FRA 2022–23 fee table", "clarification_required"),
        ("FRA fee 2025-26 MBA OBC quota", "category_unavailable"),
        ("FRA approved fees EN1111 2024-25 MBA", "institution_unavailable"),
        ("What is the FRA complaint procedure?", None),
        ("Is my college hostel fee refundable?", None),
        ("FRA B.Tech and MBA tuition 2025-26", "clarification_required"),
    ],
)
def test_fee_scope(text, status):
    assert fee_route(understand(text), SearchRequest(query=text)) == status


def published(
    body, title="Faculty schedule", host="cetcell.mahacet.org", src="MAHA_CET", table=None
):
    span = evidence(body, url="https://" + host + "/info", authority=src, table=table)
    span.source.active = True
    span.source.examination_year = None
    span.source.resolved_url = span.source.url
    span.source.title = title
    span.row.record = {"document_id": "document"}
    span.row.citations = [Citation.model_construct(**vars(span.source))]
    return Passage(EvidenceResult.model_construct(**vars(span.row)), 0, len(body))


def test_schedule_and_identifiers_separated():
    item = published("Admission requirements must be verified.", "Schedule up to Merit List")
    assert safe_excerpt(item, item.quote)
    for line in [
        "Name of Student: Person One",
        "Admission roll no: 12345",
        "Admission information test@example.org",
        "Candidate ID: 899000",
    ]:
        unsafe = published(line, "Schedule up to Merit List")
        assert not safe_excerpt(unsafe, unsafe.quote)


def test_restrict_members_even_in_helpdesk_table():
    for content, ok in [
        ("Sr.No: 3; Department: Technical; Course Name: Postgraduate Studies", True),
        ("Name: Personal Name; Course Name: Arts", False),
        ("Course Name: Law; Candidate Name: Participant", False),
        ("Course Name: Law; Email: test@example.com", False),
    ]:
        record = published(content, "Institutional helpdesk", table=2)
        assert bool(safe_excerpt(record, record.quote)) == ok


def test_removed_contact_never_in_quote_or_backing_record():
    prose = (
        "The examination centre will be available on the official website after the notification."
    )
    faq = published(
        prose + " For assistance call the NTA helpline 9988776655.",
        "FAQ",
        "jeemain.nta.nic.in",
        "NTA_JEE",
    )
    excerpt, _ = safe_excerpt(faq, faq.quote)
    assert excerpt.quote == excerpt.row.content == prose
    assert excerpt.row.record["original_end"] == len(prose)
    assert "9988776655" not in str(excerpt.row.record)


class Encoder:
    def encode(self, values, prefix):
        return [[1.0, 0.0] for _ in values]


def test_search_ignores_adjacent_academic_year_and_retains_complementary_clauses():
    spans = []
    for year in ("2024-25", "2025-26"):
        row = published(
            "Library books are loaned. Library timing is printed.", host="mmcoe.edu.in", src="MMCOE"
        )
        row.source.academic_year = year
        row.source.version = year
        row.row.academic_year = year
        spans.extend([Passage(row.row, 0, 25), Passage(row.row, 26, len(row.row.content))])
    candidate = Integrated(
        None, [(s, s.quote) for s in spans], np.tile([1.0, 0.0], (4, 1)), list(range(4)), Encoder()
    )
    result, _, _ = candidate(SearchRequest(query="MMCOE library books and timing 2025-26"))
    assert len(result.results) == 2
    assert all(item.evidence.source.academic_year == "2025-26" for item in result.results)
    missing, _, _ = candidate(SearchRequest(query="MMCOE library books 2026-27"))
    assert not missing.results


def test_keyword_ties_and_exact_priority_remain_stable():
    from app.knowledge.retrieval import rank_broad_keywords

    class DB:
        def __init__(self):
            self.batches = []

        def execute(self, sql, params):
            if "ids" not in params:
                return [(str(i), i % 97 == 0) for i in range(3010)]
            self.batches.append(len(params["ids"]))
            return sorted(((i, int(i) % 9) for i in params["ids"]), key=lambda p: (-p[1], p[0]))[
                : params["candidate"]
            ]

        def scalars(self, sql, params):
            rows = zip(params["ids"], params["ranks"], params["exact"], strict=True)
            return [
                i
                for i, _, _ in sorted(rows, key=lambda p: (-p[2], -p[1], p[0]))[
                    : params["candidate"]
                ]
            ]

    db = DB()
    binds = {"lexical": " ".join("label" + str(i) for i in range(20)), "candidate": 40}
    rows = rank_broad_keywords(db, "SELECT chunk_id FROM kb_evidence", "c.active", binds)
    expected = sorted(range(3010), key=lambda i: (i % 97 != 0, -(i % 9), str(i)))[:40]
    assert rows == [str(i) for i in expected]
    assert max(db.batches) == 256

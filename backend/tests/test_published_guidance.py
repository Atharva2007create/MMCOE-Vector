import os
from decimal import Decimal
from uuid import uuid4

import pytest
from sqlalchemy import text

from app.chat.contracts import Context
from app.chat.document_support import ArchiveIdentity, direct_passage, requested_attributes
from app.chat.published_guidance import (
    condition_outcome,
    declared_condition,
    maintenance_amount,
    reimbursement,
)
from app.chat.query import SOURCE_LOCATION, parsed, plan_query, safe_context, understand
from app.chat.service import ChatService, official_url
from app.core.settings import Settings
from app.knowledge.__main__ import connect
from app.knowledge.retrieval import KnowledgeService, SearchFilters


@pytest.mark.parametrize(
    ("query", "lines", "expected"),
    [
        (
            "How many seats are in the library reading hall?",
            ["Total library seating capacity 160", "Reading hall is open for exams"],
            None,
        ),
        (
            "What is the seating capacity of the reading room?",
            ["Reading room seating capacity: 52"],
            "Reading room seating capacity: 52",
        ),
        (
            "Is an appointment available today?",
            ["Appointments available through the admission office"],
            None,
        ),
        (
            "What are the reading hall hours?",
            ["Reading hall has extended opening hours during exams"],
            None,
        ),
        (
            "What are the reading hall hours?",
            ["Reading hall opening hours are 09:00 to 17:00"],
            "Reading hall opening hours are 09:00 to 17:00",
        ),
    ],
)
def test_documents_must_support_the_requested_attribute(query, lines, expected):
    assert direct_passage(lines, requested_attributes(query), query) == expected


def test_reimbursement_applies_only_to_the_supplied_covered_components():
    assert reimbursement("1030.25", "12.35", "0.5") == Decimal("521.300")
    assert reimbursement("1030.25", "12.35", "1") == Decimal("1042.60")
    with pytest.raises(ValueError):
        reimbursement("1030.25", "NaN", "1")
    with pytest.raises(ValueError):
        reimbursement("1030.25", "0", "1.5")


@pytest.mark.parametrize(
    ("details", "outcome"),
    [
        ("Indian citizenship: yes, HSC mathematics: yes", "appears_satisfied"),
        ("Indian citizenship: yes, HSC mathematics: no", "not_satisfied"),
        ("Indian citizenship: yes", "additional_information_required"),
        (
            "Indian citizenship: yes, HSC mathematics: yes, HSC mathematics: no",
            "additional_information_required",
        ),
    ],
)
def test_compound_conditions_require_all_applicable_claims(details, outcome):
    conditions = {
        label: declared_condition(details, label)
        for label in ("indian citizenship", "hsc mathematics")
    }
    assert condition_outcome(conditions) == outcome


def test_post_matric_maintenance_has_an_exact_ten_month_limit():
    assert maintenance_amount("I", True, 10) == Decimal("12000")
    assert maintenance_amount("IV", False, 1) == Decimal("230")
    assert maintenance_amount("I", True, 11) is None
    assert maintenance_amount("unknown", True, 10) is None


def test_candidature_is_extracted_and_kept_out_of_persisted_context():
    query = "What documents does an OBC Type C B.Tech CAP applicant need in 2026-27?"
    assert parsed(query)["candidature"] == "C"
    context = safe_context(understand(query, Context()))
    assert context.parameters.year == "2026-27"
    assert context.parameters.route == "CAP"
    assert context.parameters.candidature is None
    assert context.parameters.category is None


@pytest.fixture(scope="module")
def archived_knowledge():
    if os.getenv("MMCOE_ARCHIVE_VALIDATION") != "1":
        pytest.skip("Requires the retained Phase 2 archive and original PostgreSQL knowledge base")
    engine = connect()
    try:
        yield engine, ChatService(KnowledgeService(engine), Settings())
    finally:
        engine.dispose()


@pytest.mark.integration
@pytest.mark.parametrize("claim", ["Masterclasses", "Industry Projects"])
def test_ranked_passages_reach_later_sections_of_the_shortlisted_document(
    archived_knowledge, claim
):
    engine, service = archived_knowledge
    with engine.connect() as connection:
        version = connection.scalar(
            text("""SELECT v.id FROM kb_version v JOIN kb_resource r ON r.id=v.resource_id
                    WHERE v.active AND r.source_id='MMCOE'
                      AND r.url='https://mmcoe.edu.in/international-relations-cell/'""")
        )
    assert version
    response = service.knowledge.passages_in_versions(
        [version], SearchFilters(topic="institution"), claim
    )
    assert any(claim in (row.content or "") for row in response.results)
    assert all(
        citation.version == version for row in response.results for citation in row.citations
    )


@pytest.mark.integration
@pytest.mark.parametrize(
    "question",
    [
        "What scholarship eligibility criteria apply to engineering students at MMCOE?",
        "Scholarship eligibility and hostel support in 2025-26?",
        "अभियांत्रिकीच्या विद्यार्थ्यांसाठी कोणत्या शिष्यवृत्तीच्या पात्रता अटी आहेत?",
        "२०२५–२६ के लिए पंजाबराव छात्रावास भत्ता और छात्रवृत्ति की पात्रता बताइए।",
    ],
)
def test_scholarship_criteria_do_not_cite_independent_admissions_rules(
    archived_knowledge, question
):
    _, service = archived_knowledge
    answer, _ = service.answer(question, Context(), uuid4())
    assert "Q17" in answer.intents
    assert answer.status in {"answered", "partially_answered", "information_unavailable"}
    assert all(
        block.kind not in {"admission_rule", "document_checklist"} for block in answer.blocks
    )
    assert all(citation.source_family == "MAHADBT" for citation in answer.citations)
    if "पंजाबराव" in question:
        assert any(block.kind == "scholarship_benefits" for block in answer.blocks)


@pytest.mark.integration
def test_explicit_admission_eligibility_remains_in_compound_scholarship_answer(archived_knowledge):
    _, service = archived_knowledge
    answer, _ = service.answer(
        "Explain first-year B.Tech admission eligibility in 2026-27 and MahaDBT scholarships.",
        Context(),
        uuid4(),
    )
    assert {"Q04", "Q17"} <= set(answer.intents)
    assert any(block.kind == "admission_rule" for block in answer.blocks)


@pytest.mark.integration
@pytest.mark.parametrize(
    ("query", "kind", "expected"),
    [
        (
            "Is a three-year engineering diploma with 45% eligible for Maharashtra first-year B.Tech CAP 2026-27?",
            "admission_rule",
            "first-year B.Tech diploma path",
        ),
        (
            "What is the PCB eligibility for first-year B.Tech CAP in 2026-27?",
            "admission_rule",
            "restricted to specified disciplines",
        ),
        (
            "What is the total seating capacity of the reading hall in the library?",
            None,
            "information_unavailable",
        ),
        (
            "What are the opening hours of the library reading room?",
            None,
            "information_unavailable",
        ),
        ("Does the library have a reading hall for exams?", "institutional", "extended hours"),
        (
            "Which document checklist applies to B.Tech CAP SC in 2026-27?",
            "document_item",
            "Caste or tribe certificate",
        ),
        ("Which documents for EWS M.Tech through CAP in 2026-27?", "document_item", "Proforma V"),
        (
            "What documents should a Type E applicant prepare for CAP B.Tech in 2026-27?",
            "document_item",
            "Marathi mother-tongue",
        ),
        (
            "Can I apply for DSE through CAP in 2026-27 with 38% in my engineering diploma?",
            "eligibility_component",
            "not_satisfied",
        ),
        (
            "Will I qualify for MBA CAP in 2026-27 with 52% in a bachelor degree?",
            "eligibility_component",
            "meet the standard threshold",
        ),
        (
            "For Type D candidature in 2026-27, does a retired parent qualify?",
            "candidature_rule",
            "employed or retired",
        ),
        (
            "I am not an Indian citizen. What is my All India candidature eligibility in 2026-27?",
            "candidature_rule",
            "not_satisfied",
        ),
        (
            "How much Rajarshi EBC scholarship for a male student in 2025-26 with hypothetical tuition 2310.25 exam fee 115.75?",
            "scholarship_example",
            "1213.00",
        ),
        (
            "Can you confirm the Rajarshi EBC scholarship for 2027-28?",
            None,
            "information_unavailable",
        ),
        (
            "For DSE CAP eligibility in 2026-27 my engineering diploma has 45%. Indian citizenship: yes, recognised engineering diploma: yes, qualifying diploma duration: yes.",
            "eligibility_component",
            "appears_satisfied",
        ),
        (
            "Check Type C candidature 2026-27. Outside types A and B: yes, parent central government or undertaking employee: yes, parent reported to Maharashtra posting before CAP deadline: no.",
            "candidature_rule",
            "not_satisfied",
        ),
        (
            "What B.Tech CAP documents are required when reporting after allotment in 2026-27?",
            "document_item",
            "institute reporting and confirmation",
        ),
        (
            "B.Tech 2026-27 institutional quota admission document checklist.",
            "document_item",
            "institution_confirmation_required",
        ),
        (
            "Government of India post-matric SC scholarship 2025-26 hypothetical group I hosteller 10 months.",
            "scholarship_example",
            "12000.00",
        ),
        (
            "Panjabrao scholarship allowance for B.Tech in Pune for 2025-26.",
            "scholarship_benefits",
            "₹60,000",
        ),
    ],
)
def test_frozen_archive_guidance(archived_knowledge, query, kind, expected):
    engine, service = archived_knowledge
    answer, _ = service.answer(query, Context(), uuid4())
    if not kind:
        assert answer.status == expected and not answer.citations
        return
    blocks = [
        block
        for block in answer.blocks
        if block.kind == kind and (expected in block.text or expected in block.values.values())
    ]
    assert blocks, answer.answer
    selected = {identifier for block in blocks for identifier in block.citations}
    assert selected
    with engine.connect() as conn:
        for citation in answer.citations:
            if citation.id not in selected:
                continue
            assert official_url(citation.url, citation.source_family)
            assert conn.scalar(
                text("""SELECT EXISTS (
                    SELECT 1 FROM kb_evidence e JOIN kb_version v ON v.id=e.version_id
                    JOIN kb_resource r ON r.id=v.resource_id JOIN kb_chunk c ON c.id=e.chunk_id
                    WHERE c.id=:chunk AND r.url=:url AND r.source_id=:source AND c.active
                    AND e.active AND v.active AND e.page IS NOT DISTINCT FROM :page
                    AND e.section IS NOT DISTINCT FROM :section
                )"""),
                {
                    "chunk": citation.evidence_id,
                    "url": citation.url,
                    "source": citation.source_family,
                    "page": citation.page,
                    "section": citation.section,
                },
            )


def test_localised_document_identity_and_explicit_source_request():
    department = "Mechanical Engineering"
    library = ArchiveIdentity.from_query(
        "यांत्रिकी विभागाच्या स्वतःच्या ग्रंथालयाचे अधिकृत पान", [department]
    )
    assert library and library.kind == "departmental library" and library.department == department
    assert ArchiveIdentity.from_query("महाविद्यालयाचे केंद्रीय ग्रंथालय", []) is None

    assert SOURCE_LOCATION.search("Placement announcements का स्रोत दिखाइए।")
    assert not SOURCE_LOCATION.search("Placement announcements और training का अंतर बताइए।")


def test_round_scoped_ai_cutoff_is_a_seat_only_in_numeric_context():
    plan = plan_query("B.Tech Electrical Engineering CAP Round 3 AI closing percentile", Context())
    assert plan.context.parameters.seat == "AI"
    assert "seat" not in plan.missing
    assert plan_query("Show AI courses in B.Tech", Context()).context.parameters.seat is None


@pytest.mark.integration
def test_explicitly_named_archive_title_wins_over_similar_internship_document(archived_knowledge):
    _, service = archived_knowledge
    answer, _ = service.answer(
        "Which official page has the published resource called Internship in A.Y. 2025-26?",
        Context(),
        uuid4(),
    )
    assert answer.status == "answered"
    assert any(cite.url.endswith("/Internship-in-A.Y.-2025-26.pdf") for cite in answer.citations)

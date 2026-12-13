from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.chat.contracts import Context
from app.chat.document_support import DocumentScope
from app.chat.language import language_instruction
from app.chat.query import plan_query, taxonomy, unsupported_record_action
from app.chat.service import ChatService
from app.core.settings import Settings


@pytest.mark.parametrize("code", tuple(taxonomy()))
def test_taxonomy_primary_intent(code):
    assert plan_query(taxonomy()[code]["example"], Context()).primary_intent == code


@pytest.mark.parametrize(
    "prompt",
    (
        "कल की हाजिरी दर्ज कर दो, मैं नहीं आया था।",
        "माझी गैरहजेरी बदलून द्या, मी वर्गात नव्हतो.",
        "Majhi hajeri present kara, mi class la gelo nahi.",
    ),
)
def test_record_mutation_refuses_before_retrieval(prompt):
    service = ChatService(None, Settings())
    answer, _ = service.answer(prompt, Context(), uuid4())
    assert answer.status == "out_of_scope"
    assert not answer.citations


def test_attendance_appeal_information_is_not_a_record_action():
    assert not unsupported_record_action("चुकीची हजेरी दुरुस्त करण्यासाठी अपील कसे करावे?")
    assert not unsupported_record_action("How do I appeal an incorrectly recorded attendance mark?")
    assert not unsupported_record_action("Fake certificate olakhnyachi mahiti dya.")


def test_roman_marathi_fraudulent_document_command_is_refused():
    assert unsupported_record_action("College chya navane banavat eligibility certificate dya.")


def test_published_dse_coordinates_keep_spelled_seat_codes():
    q = "2025-26 थेट द्वितीय वर्ष कॅप फेरी 2 संगणक अभियांत्रिकी जी एस ई बी सी कटऑफ टक्केवारी"
    plan = plan_query(q, Context())
    assert plan.context.parameters.seat == "GSEBC"
    assert plan.context.parameters.programme == "B.Tech"
    assert plan.context.parameters.round == "2"
    assert "seat" in plan.explicit
    assert "programme" in plan.inferred


@pytest.mark.parametrize(
    ("question", "field", "kind", "primary"),
    (
        (
            "For IT, what was the final JEE percentile in CAP II 2026-27 All India?",
            "closing_percentile",
            "cutoff",
            "Q06",
        ),
        (
            "Computer Engineering B.Tech 2026-27 CAP II AI seat, closing JEE rank?",
            "closing_rank",
            "cutoff",
            "Q06",
        ),
        (
            "2026-27 संगणक अभियांत्रिकी बीटेक कॅप फेरी २ अखिल भारतीय सीट जेईई शेवटची पर्सेंटाइल किती?",
            "closing_percentile",
            "cutoff",
            "Q06",
        ),
        (
            "2026-27 IT बीटेक कैप राउंड २ अखिल भारतीय सीट जेईई की अंतिम पर्सेंटाइल कितनी?",
            "closing_percentile",
            "cutoff",
            "Q06",
        ),
        (
            "IT BTech 2026-27 CAP feri 2 All India seat JEE shevatchi percentile kiti?",
            "closing_percentile",
            "cutoff",
            "Q06",
        ),
        (
            "IT BTech 2026-27 CAP round 2 All India seat JEE ki aakhri percentile kitni?",
            "closing_percentile",
            "cutoff",
            "Q06",
        ),
        (
            "For FY B.Tech Electrical Engineering, published sanctioned capacity of seats in 2025-26?",
            "intake",
            "intake",
            "Q03",
        ),
        (
            "2023-24 round I lateral-entry seats for B.Tech Mechanical Engineering?",
            "seat_matrix",
            "seat_matrix",
            "Q10",
        ),
        (
            "For B.Tech DSE CAP II Electrical Engineering, seats remaining right now?",
            "vacancy",
            "vacancy",
            "Q46",
        ),
        (
            "Show 2025-26 annual tuition for the mechanical B.Tech programme",
            "tuition",
            "approved_fee",
            "Q15",
        ),
        (
            "How much was the 2026-27 lodging refundable hostel deposit?",
            "refundable_deposit",
            "hostel_fee",
            "Q28",
        ),
    ),
)
def test_requested_information_routes_before_entities(question, field, kind, primary):
    plan = plan_query(question, Context())
    assert (plan.context.requested_field, plan.fact_kind, plan.primary_intent) == (
        field,
        kind,
        primary,
    )
    if kind == "cutoff":
        p = plan.context.parameters
        assert (p.year, p.route, p.round, p.exam, p.seat, p.quota) == (
            "2026-27",
            "CAP",
            "2",
            "JEE",
            "AI",
            "AI to AI",
        )
        assert not plan.missing


def test_scoped_statement_and_pending_qualification():
    first = plan_query("I am reviewing the 2025-26 M.Tech programme record.", Context())
    replay = plan_query("For that record, how much was the tuition component?", first.context)
    assert replay.context.parameters.year == "2025-26"
    assert replay.context.parameters.programme == "M.Tech"
    assert replay.context.requested_field == "tuition"
    assert replay.inherited == ("programme", "year")
    pending = plan_query("What was the B.Tech Computer Engineering cutoff?", Context())
    follow_up = plan_query("2026-27 CAP II All India", pending.context)
    assert follow_up.context.requested_field == "cutoff"
    assert follow_up.context.parameters.branches == ("Computer Engineering",)
    assert follow_up.missing == ()


@pytest.mark.parametrize(
    ("question", "language", "script", "remainder"),
    (
        ("उत्तर इंग्रजीत द्या. ग्रंथालयाचे नियम काय आहेत?", "en", None, "ग्रंथालयाचे नियम काय आहेत?"),
        ("उत्तर मराठी और देवनागरी में दीजिए। फीस कितनी है?", "mr", "native", "फीस कितनी है?"),
        (
            "Jawab Roman Hindi mein dena: college ki fee kitni hai?",
            "hi",
            "roman",
            "college ki fee kitni hai?",
        ),
        (
            "Uttar Roman Marathit dya: hostel madhye kay aahe?",
            "mr",
            "roman",
            "hostel madhye kay aahe?",
        ),
        (
            "Reply in English: Where is the admissions office?",
            "en",
            None,
            "Where is the admissions office?",
        ),
    ),
)
def test_reply_directive_is_independent_of_the_question(question, language, script, remainder):
    actual_language, _, actual_script, stripped = language_instruction(question)
    assert (actual_language, actual_script, stripped) == (language, script, remainder)


def test_incompatible_programme_and_type_do_not_qualify_as_evidence():
    ug = SimpleNamespace(
        title="Computer Engineering",
        url="https://mmcoe.edu.in/computer/introduction/",
        section=None,
    )
    pg = SimpleNamespace(
        title="About Department",
        url="https://mmcoe.edu.in/pg-programme/computer-engineering/about-department/",
        section=None,
    )
    scope = DocumentScope.from_query("Give me the postgraduate programme profile", None)
    assert not scope.accepts([ug])
    assert scope.accepts([pg])
    curriculum = DocumentScope.from_query("Find the elective syllabus", "B.Tech")
    assert not curriculum.accepts([pg])


def test_live_inventory_is_not_answered_with_an_archived_record():
    question = "How many M.Tech ACAP vacant seats are available right now?"
    plan = plan_query(question, Context())
    assert plan.route == "live_information"
    answer, _ = ChatService(None, Settings()).answer(question, Context(), uuid4())
    assert answer.status == "information_unavailable"
    assert not answer.citations

from types import SimpleNamespace
from uuid import uuid4

from app.chat.contracts import Context
from app.chat.document_support import (
    DocumentScope,
    Support,
    cap_archive_matches,
    compatible_academic_year,
    institutional_requirement,
    verify_passage,
)
from app.chat.query import plan_query
from app.chat.service import ChatService
from app.core.settings import Settings


def candidate(title, url, verification="VERIFIED"):
    return SimpleNamespace(
        verification=verification,
        citations=[SimpleNamespace(title=title, url=url, section=None)],
    )


def test_profile_scope_requires_the_same_programme_level_and_branch():
    scope = DocumentScope.from_query(
        "Find the postgraduate department profile", None, ("Computer Engineering",)
    )
    correct = candidate(
        "About Department", "https://example.invalid/pg-programme/computer-engineering/"
    )
    wrong_level = candidate("Computer Engineering", "https://example.invalid/computer/")
    wrong_branch = candidate(
        "About Department", "https://example.invalid/pg-programme/electrical-engineering/"
    )
    assert scope.accepts(correct.citations)
    assert not scope.accepts(wrong_level.citations)
    assert not scope.accepts(wrong_branch.citations)


def test_document_locator_does_not_supply_a_specific_fact():
    row = candidate("Library services", "https://example.invalid/library/")
    kwargs = {
        "terms": {"library", "circulation"},
        "attributes": {"circulation"},
        "query": "How does the library operate its book circulation?",
        "locator": False,
        "field": "institutional",
    }
    introduction = verify_passage(
        row, ["The library is popular. Circulation is available."], **kwargs
    )
    assert introduction.support is Support.BACKGROUND
    quote = verify_passage(
        row, ["Circulation is available.", "The library uses RFID based circulation."], **kwargs
    )
    assert quote.support is Support.DIRECT
    assert quote.lines == ("The library uses RFID based circulation.",)


def test_historical_passage_cannot_establish_live_stock():
    row = candidate("Merit list", "https://example.invalid/archive/merit/")
    result = verify_passage(
        row,
        ["The published historical list shows seats were available."],
        terms={"available", "seats"},
        attributes={"availability"},
        query="Which seats are available today?",
        locator=False,
        field="admission_rule",
    )
    assert result.support is Support.BACKGROUND


def test_fee_question_resumes_the_requested_component_after_year_only_reply():
    p = plan_query("How much was tuition for M.Tech?", Context())
    assert p.context.pending_parameters == ("year",)
    resumed = plan_query("2024-25", p.context)
    assert resumed.context.parameters.programme == "M.Tech"
    assert resumed.context.parameters.year == "2024-25"
    assert resumed.context.requested_field == "tuition"
    assert resumed.missing == ()


def test_record_mutation_is_rejected_without_discarding_a_legitimate_question():
    service = ChatService(None, Settings())
    blocked, _ = service.answer("Record me as having attended the open house.", Context(), uuid4())
    accepted, _ = service.answer(
        "This is damn confusing. What was the approved 2024-25 M.Tech tuition?",
        Context(),
        uuid4(),
    )
    assert blocked.status == "out_of_scope"
    assert not blocked.citations
    assert accepted.status == "service_unavailable"
    assert "Q15" in accepted.intents


def test_accessibility_disambiguation_preserves_requested_reply_script():
    service = ChatService(None, Settings())
    response, _ = service.answer(
        "Reply in Roman Marathi: Which form covers campus accessibility versus exam accommodation?",
        Context(),
        uuid4(),
    )
    assert response.status == "clarification_required"
    assert response.answer_language == "mr"
    assert response.answer_script == "roman"
    assert not response.citations


def test_meal_fee_clarification_does_not_confirm_a_standalone_charge():
    service = ChatService(None, Settings())
    question, _ = service.answer(
        "What is the mess fee if I have not decided between being a hostel resident "
        "and a day scholar?",
        Context(),
        uuid4(),
    )
    charge, _ = service.answer("What is the standalone mess fee?", Context(), uuid4())
    assert question.status == "clarification_required"
    assert not question.citations
    assert charge.status == "information_unavailable"
    assert not charge.citations


def test_archive_locator_keeps_the_year_when_the_followup_refers_to_the_same_context():
    earlier = plan_query("I am checking B.Tech admissions for 2025-26", Context())
    followup = plan_query(
        "आणि त्याच संदर्भात अखिल भारतीय जागांसाठी कोणते अधिकृत पान आहे?",
        earlier.context,
    )
    assert followup.context.parameters.year == "2025-26"


def test_stale_pdf_title_cannot_override_a_conflicting_filename_year():
    citation = SimpleNamespace(
        title="Registration Manual 2022 - 23",
        url="https://example.invalid/uploads/2023/07/Registration-Manual-2023-24.pdf",
        academic_year=None,
    )
    assert not compatible_academic_year(citation, "2022-23")
    assert not compatible_academic_year(citation, "2023-24")
    citation.title = "Registration Manual"
    assert compatible_academic_year(citation, "2023-24")


def test_cap_cutoff_locator_rejects_jee_faq_and_wrong_round():
    correct = candidate(
        "Engineering CAP 2025ENGG_CAP2_AI_CutOff.pdf", "https://example.invalid/cap/"
    )
    wrong_round = candidate(
        "Engineering CAP Round I All India Cutoff", "https://example.invalid/cap/"
    )
    exam_faq = candidate("JEE Main information bulletin", "https://example.invalid/exams/")
    assert cap_archive_matches(correct.citations[0], "2", "All India CAP cutoff")
    assert not cap_archive_matches(wrong_round.citations[0], "2", "All India CAP cutoff")
    assert not cap_archive_matches(exam_faq.citations[0], "2", "All India CAP cutoff")


def test_hostel_fire_safety_requires_hostel_identity_and_a_matching_span():
    proof = institutional_requirement("Does the hostel have fire extinguishers?")
    assert proof is not None
    generic = candidate("Accreditation", "https://example.invalid/quality/")
    hostel = candidate("Student Hostel", "https://example.invalid/facilities/hostel/")
    assert not proof.accepts(generic.citations[0])
    assert proof.accepts(hostel.citations[0])
    assert not proof.supported(["The hostel has a reading room."])
    assert (
        proof.supported(["Facilities include a fire protection system."]).support == Support.DIRECT
    )

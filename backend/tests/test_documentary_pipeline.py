from app.chat.claim_evidence import Sufficiency, select_claim
from app.chat.document_support import institutional_requirement
from app.knowledge.disclosure import restricted_passage
from app.knowledge.documentary import split_passages, versioned_union
from app.knowledge.retrieval import Citation, EvidenceResult


def sample(version="a", body="Public transport information.", section="About", table_no=None):
    citation = Citation(
        title="Hostel Amenities",
        source="MMCOE",
        url="https://mmcoe.edu.in/facilities/hostel/",
        resolved_url="https://mmcoe.edu.in/facilities/hostel/",
        version=version,
        artifact="a",
        academic_year=None,
        examination_year=None,
        language="en",
        page=1,
        section=section,
        table_no=table_no,
        row_no=None,
        active=True,
    )
    return EvidenceResult(
        id="same-text", type="chunk", verification="VERIFIED", citations=[citation], content=body
    )


def test_fusion_preserves_versions_sharing_a_chunk():
    results = versioned_union([[sample("a"), sample("b")], [sample("b")]])
    assert [row.citations[0].version for row in results] == ["b", "a"]


def test_passage_quote_is_original_text_and_preserves_table_rows():
    body = "Student facilities.\nComplete fire protection system.\nPublished rules apply."
    row = sample(body=body)
    passages = split_passages(row)
    assert passages[1].quote == body[passages[1].start : passages[1].end]
    assert passages[1].quote == "Complete fire protection system."
    assert len(split_passages(sample(body=body, table_no=1), words=2)) == 1


def test_fact_requires_a_verified_predicate_even_from_the_right_document():
    query = "Does the hostel have fire protection?"
    req = institutional_requirement(query)
    assert req
    assert select_claim([sample()], query, requirement=req) is None
    row = sample(body="Complete fire protection system.\nSubject to published hostel rules.")
    claim = select_claim([row], query, requirement=req)
    assert claim is not None
    assert claim.sufficiency == Sufficiency.DIRECT
    assert claim.supporting_text == "Complete fire protection system."
    assert "Subject to" in claim.verified_text


def test_individual_records_withheld_and_aggregate_policy_still_available():
    url = "https://mmcoe.edu.in/archive/Internship-2026-27.pdf"
    assert restricted_passage("23 BE Sample Student Sample Employer 15-06-2026", url)
    assert restricted_passage("Sample Faculty; Age: 39; Designation: Lecturer; Gender: F", url)
    assert not restricted_passage(
        "Students can apply for internships through the placement cell.", url
    )

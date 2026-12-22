from types import SimpleNamespace

import numpy as np
from app.knowledge.common import search_form
from app.knowledge.documentary import Passage
from app.knowledge.documentary_query import interpret_documentary_query
from app.knowledge.retrieval_catalogue import RankedVersion
from overlap_probe import coalesce
from reranking import PassageReranker, document_order, field_support
from selection import select_passages, selected_overlaps


def archive_span(body, start=0, end=None, *, version="v1", row_id="chunk", page=1):
    citation = SimpleNamespace(
        version=version,
        title="Official programme notice",
        page=page,
        section="Reporting",
        table_no=None,
        row_no=None,
        academic_year=None,
    )
    parent = SimpleNamespace(
        id=row_id,
        content=body,
        citations=[citation],
        programme=None,
        route=None,
        verification="VERIFIED",
    )
    return Passage(parent, start, len(body) if end is None else end)


def test_selection_keeps_overlapping_windows_with_distinct_conditions():
    body = (
        "Submit the form before reporting. The revised deadline is 27.09.2025. Bring the receipt."
    )
    first = archive_span(body, 0, 52)
    covered = archive_span(body, 4, 38)
    revised = archive_span(body, 18, len(body))
    promoted = select_passages(
        [first, covered, revised, first], interpret_documentary_query("What is the deadline?")
    )
    assert [item.evidence for item in promoted] == [first, revised]
    assert "27.09.2025" in promoted[1].evidence.quote
    assert selected_overlaps(promoted) == {
        "exact_duplicate_windows": 0,
        "substantially_overlapping_windows": 1,
    }


def test_selection_preserves_the_same_text_from_different_versions_and_pages():
    first = archive_span("Reporting begins at 09:00.")
    second = archive_span(first.quote, page=2)
    another_version = archive_span(first.quote, version="v2")
    ranked = select_passages(
        [first, second, another_version], interpret_documentary_query("When is reporting?")
    )
    assert [item.evidence for item in ranked] == [first, second, another_version]


def test_bounded_overlap_probe_preserves_both_offsets_and_separate_versions():
    body = "An applicant needs the receipt and the revised form. The final date is 18.11.2025."
    first = archive_span(body, 0, 61)
    later = archive_span(body, 31, len(body))
    other = archive_span(body, 31, len(body), version="v2")
    merged = coalesce([first, later, other])
    assert [(item.start, item.end) for item in merged] == [(0, len(body)), (31, len(body))]
    assert merged[0].quote == body


def test_requested_date_scores_numeric_evidence_with_conditions():
    meaning = interpret_documentary_query("सुधारित अंतिम तारीख कोणती?")
    correct = search_form("सुधारित अंतिम मुदत २७.०९.२०२५ पर्यंत आहे.")
    assert field_support(meaning, correct) > field_support(
        meaning, "the admissions notice contains the deadline"
    )
    assert field_support(meaning, correct) > field_support(meaning, "issued 23.09.2025")


def test_reranker_uses_a_passage_answer_instead_of_repeated_topic_terms():
    query = interpret_documentary_query("What is the revised deadline for reporting?")
    generic = archive_span("The revised reporting deadline will appear in a notice.")
    rule = archive_span("The revised reporting deadline is 27.09.2025.", row_id="rule")
    vectors = np.array([[1.0, 0.0], [1.0, 0.0]], dtype=np.float32)
    view = vectors[0]
    test = PassageReranker([generic, rule], vectors, view, view, query)
    assert test.rank("combined") == [rule, generic]


def test_document_rank_preserves_membership_and_explicit_locator_order():
    docs = [RankedVersion(str(i), f"https://example.com/{i}", 1.0, 0.0, 1) for i in range(3)]
    support = [archive_span("The revised deadline is 27.09.2025.", version="2")]
    ordered = document_order(
        docs, support, interpret_documentary_query("What is the revised deadline?")
    )
    assert ordered[0] == docs[2] and {doc.id for doc in ordered} == {doc.id for doc in docs}
    assert (
        document_order(docs, support, interpret_documentary_query("Locate the official document"))
        == docs
    )

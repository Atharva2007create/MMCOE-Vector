"""Public fixtures only. No service or model required."""

import numpy as np
import pytest
from app.knowledge.documentary import Passage
from app.knowledge.retrieval import SearchFilters, SearchRequest
from bounded_selection import filtered_base
from clause_selection import lexical_view
from focus_selector import Focus, contained, view
from test_integrated import Encoder
from test_passage_choice import item


def service(spans):
    base = filtered_base(
        None,
        [(s, s.quote) for s in spans],
        np.tile([1.0, 0.0], (len(spans), 1)),
        range(len(spans)),
        Encoder(),
        {},
    )
    return Focus(base, lambda _: "")


def test_containment_respects_clauses_and_versions():
    a = item("Grant eligibility. Renewal is separate.", "a" * 64)
    b = item(a.quote, "b" * 64)
    spans = [Passage(a.row, 0, 5), Passage(a.row, 0, 18), Passage(a.row, 19, len(a.quote)), b]
    assert contained([0, 1, 2, 3], spans) == [1, 2, 3]
    assert contained([1, 0, 2, 3], spans) == [1, 2, 3]


@pytest.mark.parametrize(
    "original,english",
    [
        ("MBA प्रवेश शुल्क २०२४-२५ किती आहे?", "How much is the MBA application fee in 2023-24?"),
        ("MCA चे नियम काय आहेत?", "What are the rules for MBA?"),
        ("OBC साठी ७५% आवश्यक आहे का?", "Is 70% necessary for OBC?"),
        ("EWS के लिए यह शुल्क कितना है?", "How much is the SC fee?"),
    ],
)
def test_changed_constraints_do_not_become_hints(original, english):
    assert not lexical_view(original, english)


def test_section_link_preserves_source_version_and_year():
    valid = item("Aviation laboratory. Academic research programme.", "a" * 64)
    other = item("Aviation laboratory. Other programme.", "b" * 64)
    unverified = item("Aviation laboratory. Missing source verification.", "a" * 64)
    unverified.row.verification = "UNVERIFIED"
    prev = item("Aviation laboratory. Previous year.", "a" * 64, "2023-24")
    for s in (valid, other, unverified, prev):
        s.source.title = "Aviation laboratory"
        s.source.section = "Research"
    search = service([valid, other, unverified, prev])
    try:
        req = SearchRequest(
            query="MMCOE aviation research 2024-25", filters=SearchFilters(version="a" * 64)
        )
        package, _, pool = search(req)
        assert pool == [valid]
        assert [p.evidence for p in package.results] == [valid]
    finally:
        search.close()


def test_bounded_distinct_and_private():
    spans = [item(f"Only programmes with code {i} are eligible.") for i in range(42)]
    spans.append(item("Prof. Test Person and Mr. Sample Person, programme supervisors."))
    search = service(spans)
    try:
        result, _, pool = search(SearchRequest(query="Which programme code is eligible?"))
        assert len(result.results) == 24
        assert len(set(x.evidence.key for x in result.results)) == 24
        assert all("supervisors" not in s.quote for s in pool)
    finally:
        search.close()


def test_local_terminology_never_sets_numbers():
    for q in ("अर्जासाठी शुल्क किती आहे?", "किस परीक्षा का माध्यम?"):
        text, _ = view(q, "")
        assert not any(c.isdigit() for c in text)


@pytest.mark.parametrize("strong_fifth", [False, True])
def test_existing_translated_window_can_corroborate_a_missing_document(monkeypatch, strong_fifth):
    """The prior window and document rankings can disagree on the same version."""
    from app.knowledge.document_evidence import EvidencePackage
    from app.knowledge.retrieval_catalogue import RankedVersion
    from clause_selection import Clauses
    from concepts import understand
    from focus_selector import _ACTIVE

    spans = [item(f"General office instruction {i}", str(i) * 64) for i in range(5)]
    target = item("Medium of exam for aviation assessment", "a" * 64)
    target.source.title = "Aviation assessment"
    spans.append(target)
    if strong_fifth:
        spans[4] = item("Medium of exam for aviation assessment and navigation", "b" * 64)
        spans[4].source.title = "Aviation assessment and navigation"
    selector = service(spans)
    request = SearchRequest(query="विमानन परीक्षा का माध्यम कौन सा है?")
    token = _ACTIVE.set(request)
    docs = [
        RankedVersion(s.source.version, s.source.url, 1 / (i + 1), 0, 1)
        for i, s in enumerate(spans)
    ]

    def fixed(self, ids, meaning, terms, wants, docscores, record, english, extra, directory):
        record.update(ordered=ids, unique=ids, scores={})
        return EvidencePackage("available", docs, []), {}, spans

    monkeypatch.setattr(Clauses, "order", fixed)
    try:
        for extra, expected in [([], False), ([target], not strong_fifth)]:
            record = {}
            package, _, _ = selector.order(
                [0, 1, 5, 4, 2, 3],
                understand(request.query),
                set(),
                set(),
                {},
                record,
                "Aviation assessment exam medium navigation",
                extra,
                set(),
            )
            assert target in [p.evidence for p in package.results[:5]]
            if strong_fifth:
                assert record["priority"][4] > record["priority"][5] >= 12
                assert spans[4] in [p.evidence for p in package.results[:5]]
            assert (package.documents[4].id == target.source.version) == expected
            assert [p.id for p in package.documents[:4]] == [d.id for d in docs[:4]]
            assert len({p.id for p in package.documents}) == 6
    finally:
        _ACTIVE.reset(token)
        selector.close()

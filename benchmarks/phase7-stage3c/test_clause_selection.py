"""Synthetic evidence, entirely offline."""

import numpy as np
import pytest
from app.knowledge.documentary import Passage
from app.knowledge.retrieval import SearchFilters, SearchRequest
from bounded_selection import filtered_base
from clause_selection import Clauses, content_terms, lexical_view, unique_order, year_portal
from test_integrated import Encoder
from test_passage_choice import item


def make(spans):
    base = filtered_base(
        None,
        [(s, s.quote) for s in spans],
        np.tile([1.0, 0.0], (len(spans), 1)),
        range(len(spans)),
        Encoder(),
        {},
    )
    return Clauses(base, lambda q: "")


def test_siblings_and_containment():
    p = item("The diploma costs 800. The degree costs 900.")
    spans = [
        Passage(p.row, 0, 22),
        Passage(p.row, 4, 11),
        Passage(p.row, 23, len(p.row.content)),
        Passage(p.row, 0, 22),
    ]
    order, reasons = unique_order(spans, [0, 1, 2, 3])
    assert order == [0, 2] and reasons == {1: "contained", 3: "duplicate"}


@pytest.mark.parametrize(
    "host,path,year,ok",
    [
        ("cetcell.mahacet.org", "/2023-2024/", "2023-24", True),
        ("cetcell.mahacet.org", "/cap-_2023-24/", "2023-24", True),
        ("cetcell.mahacet.org", "/2024-2025/", "2023-24", False),
        ("another.example", "/2023-2024/", "2023-24", False),
        ("cetcell.mahacet.org", "/news/2023-2024/", "2023-24", False),
    ],
)
def test_archive_anchor(host, path, year, ok):
    s = item("Admission portal", year=year)
    s.source.url = "https://" + host + path
    s.source.source = "MAHA_CET"
    assert year_portal(s, year) is ok


def test_never_take_a_numeric_or_programme_substitution():
    assert not lexical_view("MS २०२४-२५ शुल्क", "MSc 2024-25 fees")
    assert not lexical_view("MBA २०२४-२५ शुल्क", "MBA 2023-24 fees")
    assert "c++" in content_terms("C + + applications")


def test_budget_distinct_content_and_guarded_parent():
    spans = [item("General tuition instructions for course " + str(i)) for i in range(34)]
    s = item("Tuition equipment allowance INR 7200 per month")
    spans.extend([s, item("Mr. Test User and Dr. Test Person, tuition supervisor.")])
    selector = make(spans)
    try:
        p, _, pool = selector(
            SearchRequest(query="What is the monthly equipment allowance amount?")
        )
        assert len(p.results) == 24 and s in [q.evidence for q in p.results[:5]]
        assert all("supervisor" not in q.quote for q in pool)
    finally:
        selector.close()


def test_pinned_programme_year_and_version():
    a = item("Allowed book grant", "a" * 64)
    b = item("Other book grant", "b" * 64)
    c = item("Other year book grant", "a" * 64, "2023-24")
    d = item("Unverified book grant", "a" * 64)
    d.row.verification = "UNVERIFIED"
    selector = make([a, b, c, d])
    try:
        pkg, _, pool = selector(
            SearchRequest(query="MMCOE book grant 2024-25", filters=SearchFilters(version="a" * 64))
        )
        assert [x.evidence for x in pkg.results] == pool == [a]
    finally:
        selector.close()

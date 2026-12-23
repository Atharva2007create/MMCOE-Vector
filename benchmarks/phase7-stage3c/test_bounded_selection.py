"""Synthetic mechanism checks. No passages from the archive."""

import numpy as np
import pytest
from app.knowledge.retrieval import SearchFilters, SearchRequest
from bounded_selection import Bounded, blocked, faithful, filtered_base, preserve
from test_integrated import Encoder
from test_passage_choice import item


@pytest.mark.parametrize(
    "body",
    [
        "Mr. Test Person and Prof. Example Person",
        "DR.Test Person\nMS.Example Person",
        "डॉ. उदाहरण व्यक्ती आणि श्री. दुसरी व्यक्ती",
        "Student name: Test Person",
        "One Example\nTwo Example\nThree Example\nFour Example",
    ],
)
def test_exclude_parent(body):
    assert blocked(item(body))


@pytest.mark.parametrize(
    "translation",
    [
        "MBA 2026-27 fees",
        "MCA 2025-26 fees",
        "EMBA 2025-26 fees",
        "MBA 2025-26 OBC fees",
        "MBA fees",
    ],
)
def test_inapplicable_views(translation):
    assert not faithful("MBA २०२५–२६ शुल्क", translation)


def test_anchors_preserve_distinct_clauses():
    body = [{str(i)} for i in range(30)]
    body[5] = body[0]
    order = preserve(list(range(5)), [5, 6], list(range(30)), body)
    assert order[:6] == [0, 1, 2, 3, 4, 6]
    assert len(set(order)) == 30


def test_block_before_ranking_and_preserve_filters():
    a = item("The library opens in June.", "a" * 64)
    b = item("The library opens in June. Dr. Test Person and Mr. Sample Person", "a" * 64)
    c = item("The library opens in May.", "b" * 64)
    spans = [a, b, c]
    base = filtered_base(
        None, [(s, s.quote) for s in spans], np.tile([1.0, 0.0], (3, 1)), range(3), Encoder(), {}
    )
    assert base.spans == [a, c]
    selector = Bounded(base, lambda q: "")
    try:
        req = SearchRequest(query="MMCOE library hours", filters=SearchFilters(version="a" * 64))
        package, _, pool = selector(req)
        assert pool == [a] and [x.evidence for x in package.results] == [a]
        assert not selector(SearchRequest(query="MMCOE library hours 2026-27"))[0].results
    finally:
        selector.close()

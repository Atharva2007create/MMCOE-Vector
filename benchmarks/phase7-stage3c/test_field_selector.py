"""Synthetic private field selector checks. No archived questions or downloads."""

from types import SimpleNamespace

from app.knowledge.retrieval import SearchFilters, SearchRequest
from field_selector import FieldSelector, reorder
from focus_selector import words
from test_focus_selector import service
from test_passage_choice import item


def example(*bodies):
    lines = ["library opening notice"] * 5 + list(bodies)
    return SimpleNamespace(
        normal=lines,
        body_words=[words(s) for s in lines],
        versions=list(range(len(lines))),
        sections=["benefits"] * len(lines),
        authorities=["MAHADBT"] * len(lines),
        headings=[{"forest", "merit"}] * len(lines),
        labels=[set()] * len(lines),
    )


def test_table_group_and_header():
    service = example("group 30 : 10/20", "group 3 : 20/10")
    order = list(range(7))
    q = "Forest merit grants for group 3"
    assert reorder(service, q, "", order, False) == order
    assert reorder(service, q, "", order) == [0, 1, 2, 3, 6, 4, 5]
    assert reorder(service, "Forest merit grants for group 9", "", order) == order


def test_same_text_across_versions_is_not_disambiguation():
    body = "income limit of 3 lakhs"
    service = example(body, body)
    order = list(range(7))
    assert reorder(service, "Forest merit income limit", "", order) == order


def test_ignore_navigation_and_contact_numbers():
    service = example("mobile number on file", "desktop and laptop supported")
    order = list(range(7))
    service.sections[-1] = "related links"
    assert reorder(service, "Forest merit devices", "", order) == order


def test_fixed_scan_budget():
    service = example(*(["general"] * 315 + ["income limit 500"]))
    order = list(range(321))
    assert reorder(service, "Forest merit income limit", "", order) == order


def test_match_preserves_source_year_and_disclosure():
    valid = item("Botany lab room no. 700", "a" * 64)
    other = item("Botany lab room no. 710", "b" * 64)
    stale = item("Botany lab room no. 810", "a" * 64, "2023-24")
    pending = item("Botany lab room no. 910", "a" * 64)
    pending.row.verification = "UNVERIFIED"
    private = item(
        "Prof. Sample Person and Mr. Example Name. Botany room no. 510", "a" * 64
    )
    parent = service([valid, other, stale, pending, private])
    target = FieldSelector(parent.base, lambda _: "")
    try:
        req = SearchRequest(
            query="MMCOE botany room 2024-25", filters=SearchFilters(version="a" * 64)
        )
        pkg, _, pool = target(req)
        assert pool == [valid]
        assert [x.evidence for x in pkg.results] == [valid]
    finally:
        target.close()
        parent.close()

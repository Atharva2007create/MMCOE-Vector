"""Checks for bounded, private navigation and the independent quotation screen."""

from dataclasses import replace
from types import SimpleNamespace

from navigator import (
    edition_choices,
    excerpt_is_supported,
    released_preview,
    source_label,
    supported,
)
from test_locator import PAGE


def sample(body="Laboratory opening hours"):
    cite = SimpleNamespace(
        active=True,
        source="MMCOE",
        title="Campus",
        section="Laboratory",
        url=PAGE.url,
        resolved_url=PAGE.url,
        table_no=None,
    )
    return SimpleNamespace(content=body, citations=[cite])


def test_path_aliases_are_explicit():
    other = replace(
        PAGE, version="different", url="https://mmcoe.edu.in/mechanical/laboratory/"
    )
    assert len(edition_choices([(PAGE, True), (other, True)], None)) == 2
    for invalid in [
        replace(other, academic_year=None),
        replace(other, url=PAGE.url),
        replace(other, section="Unrelated"),
        replace(other, url="https://example.invalid/mechanical/"),
    ]:
        assert not edition_choices([(PAGE, True), (invalid, True)], None)


def test_literal_support_and_order():
    assert excerpt_is_supported("Alpha […] Omega", "Alpha beta Omega")
    assert not excerpt_is_supported("Omega […] Alpha", "Alpha beta Omega")
    assert not excerpt_is_supported("Alpha 2026", "Alpha 2025")
    assert not excerpt_is_supported("Alpha […] Alpha", "Alpha")


def test_row_identity():
    r = sample()
    assert supported(r, r.content)
    assert not supported(r, "Unrelated")
    c = r.citations[0]
    c.resolved_url = "https://example.invalid/redirect"
    assert not supported(r, r.content)
    c.resolved_url = PAGE.url
    c.active = False
    assert not supported(r, r.content)


def test_sensitive_metadata_and_body():
    r = sample("Laboratory\ncontact@example.invalid")
    assert not supported(r, r.content)
    assert released_preview(r, 35) == "Laboratory"
    r.citations[0].section = "contact@example.invalid"
    assert "@" not in source_label(r)
    assert not released_preview(r, 35)


def test_table_not_split():
    r = sample("A complete table row exceeding budget")
    r.citations[0].table_no = 1
    assert not released_preview(r, 12)

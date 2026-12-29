"""Scope, privacy, ambiguity and bounded directory regressions."""

from dataclasses import replace

from directory_nav import directory_choices
from test_locator import PAGE

ROOT = replace(PAGE, version="central", url="https://mmcoe.edu.in/robotics/")
PG = replace(
    PAGE, version="pg", url="https://mmcoe.edu.in/pg-programme/mechanical/robotics/"
)


def test_distinct_department_and_programme_links():
    entries = [(e, True) for e in (ROOT, PAGE, PG)]
    labels = [label for label, _ in directory_choices(entries, None)]
    assert len(set(labels)) == 3
    assert any(label.startswith("PG ") for label in labels)
    assert any(label.startswith("Department ") for label in labels)
    assert not directory_choices(entries, "2023-24")
    assert not directory_choices(entries * 5, None)


def test_directory_does_not_assume_equivalence():
    for change in (
        {"section": "Other"},
        {"final_url": PAGE.url},
        {"url": "https://example.org/page/"},
        {"url": PAGE.url},
    ):
        assert not directory_choices(
            [(PAGE, True), (replace(ROOT, **change), True)], None
        )
    assert not directory_choices([(ROOT, False), (PAGE, True)], None)


def test_file_dates_are_distinct_labels_only():
    first = replace(
        PAGE,
        title="Committee Minutes",
        url="https://mmcoe.edu.in/uploads/Minutes-Jan-2023.pdf",
        academic_year=None,
        section=None,
    )
    second = replace(first, version="two", url=first.url.replace("Jan", "Feb"))
    choices = directory_choices([(first, False), (second, False)], None)
    assert len(choices) == 2 and all(e.academic_year is None for _, (e, _) in choices)
    for url in [
        first.url,
        second.url.replace("Minutes", "Report"),
        second.url.replace("Feb", "Unknown"),
    ]:
        assert not directory_choices(
            [(first, False), (replace(second, url=url), False)], None
        )
    assert not directory_choices([(first, False), (second, False)], "2023-24")

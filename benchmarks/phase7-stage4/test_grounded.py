"""Synthetic checks for private archive navigation only."""

from copy import deepcopy

import pytest
from grounded import cover, index_line, same_locator, table_preview
from test_bound_nav import sample


def pair():
    direct = sample()
    old = deepcopy(direct)
    c = old.citations[0]
    c.url = c.url.replace("/departments", "")
    c.version = "earlier"
    return direct, old


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("active", False),
        ("section", "Other"),
        ("page", 2),
        ("table_no", 2),
        ("row_no", 7),
        ("source", "OTHER"),
        ("title", "Other"),
        ("version", "one"),
        ("academic_year", "2023-24"),
        ("resolved_url", "https://mmcoe.edu.in/"),
        ("url", "https://mmcoe.edu.in/civil/robotics/"),
    ],
)
def test_alias_must_be_same_locator(field, value):
    direct, old = pair()
    assert same_locator(direct, old)
    setattr(old.citations[0], field, value)
    assert not same_locator(direct, old)


@pytest.mark.parametrize(
    ("field", "value"),
    [("verification", "VERIFIED"), ("content", "Different"), ("id", "different")],
)
def test_same_title_insufficient(field, value):
    direct, old = pair()
    setattr(old, field, value)
    assert not same_locator(direct, old)


def test_requested_cover():
    row = sample()
    c = row.citations[0]
    c.table_no = c.row_no = c.section = None
    c.title = "Robotics Syllabus"
    row.content = "Syllabus for Robotics\nUnrelated matter"
    assert cover(row, "Where is the robotics syllabus?") == "Syllabus for Robotics"
    assert not cover(row, "Where is the electrical syllabus?")
    c.page = 2
    assert not cover(row, c.title)


def test_programme_label_no_figures():
    row = sample()
    row.content = (
        "Sr.No: 1; Programme Name: Engineering; Faculty Name: Science; Intake: 60"
    )
    assert index_line(row, "Sr.No: 1; Programme Name: Engineering", "Engineering")
    assert not index_line(row, "Intake: 60", "Engineering")
    row.citations[0].title = "Student List"
    assert not index_line(row, "Sr.No: 1; Programme Name: Engineering", "Engineering")


def test_table_requires_full_scope_and_safe_row():
    row = sample()
    c = row.citations[0]
    c.section = None
    c.title = "Industry Partners"
    row.content = "Organisation: Example; Activity: Training"
    assert table_preview(row, row.content, "link to Industry Partners")
    assert not table_preview(row, row.content, "link to Industry")
    assert not table_preview(row, "Organisation: Example", c.title)
    row.content += "; Student name: withheld"
    assert not table_preview(row, row.content, c.title)

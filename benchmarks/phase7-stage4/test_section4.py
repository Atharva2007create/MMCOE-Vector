from dataclasses import replace
from types import SimpleNamespace

import pytest
from app.chat.contracts import Parameters
from bound_nav import Binding
from cited4 import named, span
from scope4 import canonical, conflict, inside, verified_index
from test_bound_nav import sample
from test_locator import PAGE


def test_year_and_programme():
    assert conflict(PAGE, "Robotics 2022-23") == "cycle"
    assert conflict(PAGE, "Robotics 2024-25") is None
    assert (
        conflict(replace(PAGE, title="M.Tech Robotics"), "MBA Robotics") == "programme"
    )


def test_alias_retains_original():
    page = replace(PAGE, final_url=PAGE.url)
    row = SimpleNamespace(
        id="old",
        source_id=page.source,
        title=page.title,
        url=page.url.replace("/departments", ""),
    )
    target = canonical(page, row)
    assert target.original == row.url and target.target == page.url
    assert target.version == "old" and target.canonical_version == page.version
    assert target.department == "mechanical" and target.year == page.academic_year
    row.url = row.url.replace("mechanical", "civil")
    assert not canonical(page, row)


def test_section_and_table():
    row = sample()
    assert named(row, "link to Laboratory in Robotics")
    assert not named(row, "link to Robotics")
    row.content = "Programme: Robotics; Course name: Engineering"
    assert span(row, row.content, "Robotics")
    assert not span(row, "Programme: Robotics", "Robotics")
    assert not span(row, row.content + "; missing header", "Robotics")


@pytest.mark.parametrize(
    "title",
    [
        "Student list",
        "Internships",
        "Faculty publications",
        "PlacementS",
        "Activity Planner",
    ],
)
def test_roster_never_displayed(title):
    row = sample()
    c = row.citations[0]
    c.table_no = c.row_no = None
    c.title = title
    assert not span(row, row.content, title, contextual=True)


def test_contextual_scope():
    row = sample()
    row.citations[0].table_no = None
    assert span(
        row, "Internships are part of the curriculum.", "Laboratory", contextual=True
    )
    assert not span(row, "Student name: hidden", "Laboratory", contextual=True)
    assert not span(row, "2023-24 notices", "Laboratory 2024-25", contextual=True)


def test_public_alternative_must_be_verified_and_bounded():
    assert not verified_index(
        None, [PAGE], Parameters(year=PAGE.academic_year), "Laboratory"
    )
    assert not verified_index(
        None, [PAGE] * 9, Parameters(year=PAGE.academic_year), "Laboratory"
    )


def test_bounded_search_is_edition_bound():
    class Session:
        def execute(self, sql, p):
            assert "LIMIT 24" in str(sql) and "v.id=:version" in str(sql)
            assert p["version"] == PAGE.version and p["heading"] == "Laboratory"
            assert p["url"] == PAGE.url and p["year"] == PAGE.academic_year
            assert p["anchor"] == "Laboratory" and p["specific"]
            return SimpleNamespace(mappings=lambda: SimpleNamespace(all=list))

    assert not inside(Session(), PAGE, True, "Where is Laboratory in Robotics?")


def test_binding_rejects_changed_identity():
    row = sample()
    b = Binding.bind(row, PAGE, True)
    assert b and b.supports(row, row.content)
    row.citations[0].version = "other"
    assert not b.supports(row, row.content)

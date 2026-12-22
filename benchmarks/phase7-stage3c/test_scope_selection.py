"""Synthetic scope checks with different years, departments and deadline clauses."""

from types import SimpleNamespace as Record

import pytest
from app.knowledge.documentary import Passage
from app.knowledge.documentary_query import interpret_documentary_query
from scope_selection import deadline_evidence, eligible, portal, scoped


def evidence(
    body,
    *,
    url="https://mmcoe.edu.in/facts",
    authority="MMCOE",
    year=None,
    status="VERIFIED",
    version="one",
    section="",
    table=None,
):
    source = Record(
        source=authority,
        version=version,
        url=url,
        section=section,
        page=1,
        title="Official information",
        academic_year=year,
        table_no=table,
        row_no=None,
    )
    parent = Record(
        id=body,
        content=body,
        verification=status,
        academic_year=year,
        programme=None,
        route=None,
        citations=[source],
    )
    return Passage(parent, 0, len(body))


@pytest.mark.parametrize(
    ("year", "status", "ok"),
    [
        (None, "VERIFIED", False),
        ("2025-26", "VERIFIED", False),
        ("2026-27", "PARTIALLY_VERIFIED", False),
        ("2026-27", "UNVERIFIED", False),
        ("2026-27", "WITHHELD", False),
        ("2026-27", "VERIFIED", True),
    ],
)
def test_never_assume_mmcoe_year_from_neighboring_record(year, status, ok):
    record = evidence("2026-27 general fee statement", year=year, status=status)
    assert eligible(record, ("2026-27",)) == ok


def test_other_source_cannot_fill_empty_college_request():
    external = evidence("State rule", authority="MAHA_CET", url="https://cetcell.mahacet.org/")
    _, items, _, status = scoped(
        interpret_documentary_query("MMCOE 2026-27 fees"), [external], [], {}
    )
    assert not items and status == "no_verified_evidence"


def test_archive_url_year_is_independent_of_table_year():
    def arch(y, statement):
        return evidence(statement, url=f"https://dse{y}.mahacet.org.in/", authority="MAHA_CET")

    wanted = arch(2022, "Archived matrix for 2021-22")
    newer = arch(2023, "Archived matrix for 2022-23")
    query = interpret_documentary_query(
        "2022 Maharashtra direct second year engineering portal matrix"
    )
    _, items, _, status = scoped(query, [newer, wanted], [], {})
    assert status == "portal_candidate"
    assert [x.evidence for x in items] == [wanted]
    assert not scoped(query, [newer], [], {})[1]
    assert not portal(
        evidence("matrix", authority="MAHA_CET", url="https://dse2022.mahacet.org.in.invalid/")
    )


def test_distinct_programme_deadlines_require_clarification():
    issue = evidence("Notice issued 09.09.2022")
    first = evidence("Diploma ends on २१.०९.२०२२.")
    second = evidence("Master's closes on 26/09/2022.")
    rows = [
        evidence("Diploma; Closing date: 21-09-2022; Upload deadline: 30-09-2022", table=1),
        evidence("Master's; Last date: 26-09-2022", table=1),
    ]
    flattened = evidence("Schedule 09.09.2022 21.09.2022 26.09.2022")
    matched, status = deadline_evidence([issue, flattened, first, second, *rows])
    assert status == "clarify_programme" and issue not in matched
    assert first in matched and second in matched and flattened not in matched
    assert deadline_evidence([issue, rows[0]]) == ([], "date_unresolved")
    assert deadline_evidence([issue, *rows])[1] == "clarify_programme"


def test_membership_prose_is_distinct_from_a_personal_roster():
    assert eligible(evidence("Student members are invited to a chapter meeting."), ())
    for label in ["Student member department", "Student members and grades", "SGPA 9.70"]:
        assert not eligible(evidence(label), ())


def test_private_benchmark_is_unchanged():
    from pilot import HERE
    from scorecard import load
    from selector_inputs import digest
    from selector_score import report

    frozen = load(HERE / "selector-results.json")
    assert frozen["protocol_sha256"] == digest((HERE / "selector-protocol.md").read_bytes())
    assert len(frozen["rows"]) == len({r["request"]["index"] for r in frozen["rows"]}) == 20
    assert report(frozen["rows"]) == frozen["observations"]
    assert frozen["observations"]["tokens"]["total_tokens"] == 37829


def test_same_version_section_recovery_filters_rosters():
    query = interpret_documentary_query("Mechanical engineering department objectives")
    query.explicit["branches"] = ("Mechanical Engineering",)
    url = "https://mmcoe.edu.in/departments/mechanical-engineering/"
    intro = evidence("Department overview", url=url)
    section = evidence("Graduate competencies", url=url, section="Educational Objectives")
    other = evidence("Unrelated", url=url, section="Objectives", version="two")
    roster = evidence("SGPA 9.90", url=url, section="Objectives")
    _, items, _, status = scoped(query, [intro], [], {"one": [roster, other, section]})
    assert status == "section_candidate"
    assert [item.evidence for item in items] == [section, intro]

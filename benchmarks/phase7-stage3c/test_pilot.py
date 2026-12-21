from types import SimpleNamespace

from app.knowledge.documentary import Passage
from cohort import choose_rows, context, passage_units, schemes
from pilot import supports


def archive_row(**overrides):
    return {
        "source": "MAHADBT",
        "version": "public",
        "title": "SchemeData",
        "section": "Eligibility",
        "body": "The authority publishes eligibility conditions.",
        "url": "https://mahadbt.maharashtra.gov.in/SchemeData/Example",
        "content_hash": "public",
        "evidence_id": "public",
        "academic_year": None,
        "examination_year": None,
        **overrides,
    }


def test_private_parent_and_heading_are_excluded_before_sampling():
    visible = archive_row()
    restricted_parent = archive_row(
        body="Name of the student: Example Person", evidence_id="private1"
    )
    restricted_heading = archive_row(section="Candidate Name", evidence_id="private2")
    rows, counters = choose_rows([visible, restricted_parent, restricted_heading])
    assert rows == [visible]
    assert counters["privacy_or_empty"] == 2


def test_scheme_context_requires_a_supported_heading_in_the_same_version():
    row = archive_row()
    agreed = archive_row(section="Official Example Scholarship Scheme")
    unrelated = archive_row(section="Other Scholarship Scheme", version="other")
    resolved = schemes([row, agreed, unrelated])
    assert resolved["public"] == agreed["section"]
    searchable = context(row, resolved["public"], SimpleNamespace(quote=row["body"]))
    assert "Official Example Scholarship Scheme" in searchable
    assert "Other Scholarship" not in searchable
    assert "Academic year" not in searchable
    conflicting = archive_row(section="Equally Supported Scholarship Scheme")
    assert "public" not in schemes([row, agreed, conflicting])


def test_source_offsets_preserve_long_prose_and_whole_rows():
    body = " ".join(f"token{i}" for i in range(210))
    parent = SimpleNamespace(content=body, citations=[SimpleNamespace(table_no=None)])
    parts = passage_units(parent)
    assert len(parts) == 3
    assert parts[0].start == 0 and parts[-1].end == len(body)
    assert all(left.end > right.start for left, right in zip(parts, parts[1:]))
    parent.citations[0].table_no = 1
    assert [span.quote for span in passage_units(parent)] == [body]


def test_literal_evidence_matching_requires_version_and_exact_fra_row():
    parent = SimpleNamespace(
        content="Approved fee\n  as printed",
        citations=[SimpleNamespace(version="v1")],
        id="row1",
    )
    passage = Passage(parent, 0, len(parent.content))
    case = {
        "expect": {
            "evidence": [
                {"version_id": "v1", "evidence_id": "row1", "passage": "approved fee as printed"}
            ]
        }
    }
    assert supports(passage, case)
    parent.id = "row2"
    assert not supports(passage, case)
    parent.id = "row1"
    parent.citations[0].version = "v2"
    assert not supports(passage, case)

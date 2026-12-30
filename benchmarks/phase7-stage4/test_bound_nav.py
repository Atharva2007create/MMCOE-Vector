from dataclasses import replace
from types import SimpleNamespace

import pytest
from archive_registry import Source
from bound_nav import Binding
from review_votes import FIELDS, adjudicate
from test_locator import PAGE


def sample():
    c = SimpleNamespace(
        active=True,
        source=PAGE.source,
        url=PAGE.url,
        resolved_url=PAGE.url,
        version=PAGE.version,
        title=PAGE.title,
        academic_year=PAGE.academic_year,
        section=PAGE.section,
        page=1,
        table_no=1,
        row_no=2,
    )
    return SimpleNamespace(
        id="one",
        citations=[c],
        verification=PAGE.status,
        content="Robot control and motion planning",
    )


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("version", "another"),
        ("academic_year", "2019-20"),
        ("active", False),
        ("row_no", 3),
        ("table_no", 4),
        ("page", 2),
        ("section", "Another"),
        ("resolved_url", "https://example.com/"),
    ],
)
def test_claim_identity(field, value):
    row = sample()
    binding = Binding.bind(row, PAGE, True)
    assert binding.supports(row, row.content)
    assert not binding.supports(row, "Other content")
    setattr(row.citations[0], field, value)
    assert not binding.supports(row, row.content)


def test_unsectioned_table_requires_document_scope():
    row = sample()
    row.citations[0].section = None
    assert Binding.bind(row, PAGE, True) is None
    entry = replace(PAGE, section=PAGE.title)
    assert Binding.bind(row, entry, True)
    row.citations[0].table_no = None
    assert Binding.bind(row, entry, True) is None


def test_no_review_upgrades():
    r = sample()
    r.verification = "VERIFIED"
    assert Binding.bind(r, PAGE, True) is None
    r.verification = "WITHHELD"
    assert Binding.bind(r, replace(PAGE, status="WITHHELD"), True) is None


def test_canonical_destination_insufficient():
    direct = Source(
        "abc",
        "MMCOE",
        PAGE.url,
        PAGE.url,
        "Robotics",
        "2024-25",
        "UNVERIFIED",
        "abc",
        True,
        True,
    )
    alias = replace(direct, url=PAGE.url + "alias/", version="other")
    assert alias.relation(direct) == "same archived content"
    assert replace(alias, year="2023-24").relation(direct) == "destination only"
    assert replace(alias, extraction="def").relation(direct) == "destination only"
    assert replace(alias, text_ok=False).relation(direct) == "unresolved"
    assert replace(alias, final="https://example.com/").relation(direct) == "unresolved"


def test_blinded_ratings():
    passed = ("pass",) * len(FIELDS)
    failed = ("fail",) + passed[1:]
    assert adjudicate(passed, None) == "pending"
    assert adjudicate(passed, failed) == "unresolved"
    assert adjudicate(passed, failed, failed) == "fail"
    assert adjudicate(passed, passed) == "pass"


def test_strict_regression_floor_and_review_separation():
    import json
    from pathlib import Path

    root = Path(__file__).parent
    prior, current = (
        [json.loads(x) for x in (root / f"{label}.jsonl").read_bytes().splitlines()]
        for label in ("portal", "evidence")
    )
    reviews = json.loads((root / "evidence-revised.json").read_bytes())["cases"]
    assert len(current) == len(prior) == 280
    for x, y in zip(prior, current, strict=True):
        assert all(x[k] == y[k] for k in ("id", "question", "expected", "retained"))
        assert all(y["checks"][k] is True for k, v in x["checks"].items() if v is True)
        if x["passed"]:
            assert y["passed"] and all(
                x[k] == y[k] for k in ("claims", "citations", "status")
            )
        if y["id"] in reviews:
            assert reviews[y["id"]]["strict"] == y["passed"]


def test_empty_reviews_cannot_pass(tmp_path):
    from review_votes import aggregate

    a, b = tmp_path / "a.csv", tmp_path / "b.csv"
    for path in (a, b):
        path.write_text("review_key," + ",".join(FIELDS) + "\n")
    assert aggregate([a, b])["panel"] == {"pending": 70}
    with pytest.raises(ValueError):
        aggregate([a, a])

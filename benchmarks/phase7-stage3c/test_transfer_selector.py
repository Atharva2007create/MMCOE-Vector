"""Synthetic tests for the isolated transfer experiment."""

from app.knowledge.retrieval import SearchFilters, SearchRequest
from test_focus_selector import service
from test_passage_choice import item
from transfer_selector import Transfer


def test_only_eligible_windows_can_move():
    spans = [item(f"Robotics laboratory practice {i}.", "a" * 64) for i in range(32)]
    spans.extend(
        [
            item("Robotics laboratory practice for 12 hours.", "a" * 64),
            item("Robotics laboratory practice for 24 hours.", "b" * 64),
            item(
                "Prof. Test Person and Mr. Sample Person, robotics laboratory practice for 48 hours.",
                "a" * 64,
            ),
        ]
    )
    parent = service(spans)
    target = Transfer(parent.base, lambda _: "")
    request = SearchRequest(
        query="How many hours of robotics laboratory practice?",
        filters=SearchFilters(version="a" * 64),
    )
    try:
        ref, _, pool = parent(request)
        pkg, _, after = target(request)
        assert pool == after
        assert len(pkg.results) == 24
        assert [x.evidence.key for x in pkg.results[:4]] == [
            x.evidence.key for x in ref.results[:4]
        ]
        assert len({x.evidence.key for x in pkg.results}) == 24
        assert any("12 hours" in x.evidence.quote for x in pkg.results[:5])
        assert all(
            x.evidence.source.version == "a" * 64 and "48 hours" not in x.evidence.quote
            for x in pkg.results
        )
    finally:
        target.close()
        parent.close()


def test_year_guard_applies_before_unit_matching():
    valid = item("Aviation practical. Duration pending.", "a" * 64)
    unverified = item("Aviation practical. Duration 8 hours.", "a" * 64)
    unverified.row.verification = "UNVERIFIED"
    stale = item("Aviation practical. Duration 6 hours.", "a" * 64, "2023-24")
    parent = service([valid, unverified, stale])
    target = Transfer(parent.base, lambda _: "")
    try:
        pkg, _, pool = target(
            SearchRequest(
                query="MMCOE aviation practical 2024-25 how many hours?",
                filters=SearchFilters(version="a" * 64),
            )
        )
        assert pool == [valid]
        assert [p.evidence for p in pkg.results] == [valid]
    finally:
        target.close()
        parent.close()


def test_incidental_year_and_government_do_not_request_an_answer_field():
    from transfer_selector import FIELDS

    for query in (
        "government scheme for the previous year",
        "sarkari college tuition",
        "वर्षाचे reimbursement",
    ):
        assert not any(rx.search(query) for rx, _ in FIELDS)


def test_scheme_title_without_eligible_clause_has_no_weight():
    from transfer_selector import score

    terms = {"education", "grant"}
    assert (
        score(terms, "eligibility", terms, "apply now", set(), [], {"eligibility"}) == 0
    )

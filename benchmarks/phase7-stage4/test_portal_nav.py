"""Private portal boundaries."""

from dataclasses import replace

import pytest
from locator import Entry
from portal_nav import portal_choices


def portal(host, path="HomePage"):
    url = f"https://{host}.mahacet.org/StaticPages/{path}"
    return Entry(
        host,
        "Examination authority",
        url,
        "MAHA_CET",
        "2025-26",
        None,
        "UNVERIFIED",
        url,
    )


def test_navigation_labels_and_no_implicit_scope():
    a, b = portal("fe2025"), portal("me2025")
    opts = [(a, False), (b, False)]
    assert {key for key, _ in portal_choices(opts, None)} == {
        "FE 2025-26 / Portal",
        "ME 2025-26 / Portal",
    }
    assert not portal_choices(opts, "2025-26")
    assert not portal_choices(opts * 7, None)
    assert not portal_choices([(a, True), (b, True)], None)


@pytest.mark.parametrize(
    "overrides",
    [
        {"source": "MMCOE"},
        {"final_url": "https://example.org/"},
        {"academic_year": "2024-25"},
        {"title": "Unrelated resource"},
    ],
)
def test_reject_ambiguous_or_mismatched_entries(overrides):
    a, b = portal("fe2025"), portal("me2025")
    assert not portal_choices([(a, False), (replace(b, **overrides), False)], None)


def test_do_not_expose_query_links_or_guess_hosts():
    a = portal("fe2025")
    for b in [
        a,
        portal("se2025"),
        portal("me2025", "HomePage?name=test"),
        portal("me2025", "Results"),
    ]:
        assert not portal_choices([(a, False), (b, False)], None)

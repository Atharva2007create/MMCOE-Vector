"""Synthetic controls for the offline Stage 4 selector."""

from types import SimpleNamespace

import pytest
from app.chat.contracts import Parameters
from app.chat.query import Context, plan_query, safe_context
from candidate import refined_form, score, tokens, window


@pytest.mark.parametrize(
    "url,title,params",
    [
        ("/", "Round notice", {}),
        (
            "/departments/electrical/visits/",
            "Visits",
            {"branches": ("Mechanical Engineering",)},
        ),
        ("/fees/", "MBA fees", {"programme": "B.Tech"}),
        ("/cap/", "CAP notice 2024-25", {"year": "2025-26"}),
        ("/cap/", "DSE CAP notice", {"route": "CAP"}),
        ("/cap/", "CAP notice", {"route": "DSE CAP"}),
    ],
)
def test_wrong_scope(url, title, params):
    c = SimpleNamespace(
        url="https://mmcoe.edu.in" + url, title=title, section=None, academic_year=None
    )
    assert score(c, Parameters(**params), tokens(title), True) is None


def test_heading_with_row():
    text = "Laboratory hours\nMonday | 09:00 to 11:00"
    assert window(text, {"monday"}, True) == text


def test_exclude_private():
    assert "@" not in window("Hours\nstudent@example.invalid\nFriday", {"hours"}, True)


@pytest.mark.parametrize(
    "text,form",
    [
        ("कृपया MBA साठी शुल्क सांगा.", "native-mr"),
        ("Meri fees kab deni hai?", "roman-hi"),
        ("Is the library open, मला सांगा.", "mixed-mr"),
        ("MBA का आधिकारिक पृष्ठ कहाँ है?", "native-hi"),
        ("Please दिखाइए course list.", "mixed-hi"),
    ],
)
def test_language(text, form):
    assert refined_form(text).form == form


def test_private_followup():
    ctx = plan_query("B.Tech 2025-26 DSE CAP Round 1 GSC cutoff", Context()).context
    assert ctx.parameters.seat == "GSC"
    stored = safe_context(ctx)
    assert stored.parameters.seat is None
    assert stored.parameters.programme == "B.Tech"
    assert stored.parameters.year == "2025-26"

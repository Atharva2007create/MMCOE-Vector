"""Decision intents."""

import pytest

from app.chat.query import Context, plan_query


@pytest.mark.parametrize(
    ("question", "code"),
    [
        ("Help me compare two colleges for engineering", "Q42"),
        ("Institute comparison करायची आहे", "Q42"),
        ("I want real-time admissions updates", "Q46"),
        ("Live admission status बताइए", "Q46"),
        ("Personalized admission advice please", "Q47"),
        ("Personalised multi-constraint recommendations द्या", "Q47"),
    ],
)
def test_decision_requests(question, code):
    assert code in plan_query(question, Context()).context.intents


@pytest.mark.parametrize(
    ("question", "code"),
    [
        ("Compare hostel fees and transport costs", "Q42"),
        ("Where can I watch a live campus tour?", "Q46"),
        ("Personalized greeting for graduation", "Q47"),
    ],
)
def test_unrelated_requests(question, code):
    assert code not in plan_query(question, Context()).context.intents

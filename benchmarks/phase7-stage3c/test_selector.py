"""Offline regressions for the private Stage 3C diagnostic. No live provider or archive."""

import json
from copy import deepcopy

import httpx
import pytest
from app.knowledge.documentary_query import interpret_documentary_query
from selector_inputs import (
    PROMPT_LIMIT,
    allowed,
    body_for,
    diagnostic,
    digest,
    excerpt,
    pack_hash,
    schema,
)
from selector_score import read_ledger, selected
from selector_trial import MODEL, approval, provider_call, run, validate


def result():
    return {
        "status": "supported",
        "ranked": ["A", "B"],
        "primary": ["A"],
        "conditions": ["B"],
        "conflicts": [],
        "inapplicable": ["C"],
    }


@pytest.mark.parametrize(
    "change",
    [
        {"primary": ["D"]},
        {"conditions": ["A"]},
        {"conflicts": ["A"]},
        {"conditions": ["B", "B"]},
        {"inapplicable": "C"},
        {"status": "insufficient"},
        {"primary": []},
        {"status": "maybe"},
        {"ranked": ["B", "A"]},
        {"extra": "free text"},
        {"ranked": ["A", 1]},
        {"ranked": ["A", "B", "C", "D", "E", "F"]},
    ],
)
def test_fail_closed_on_bad_selection(change):
    with pytest.raises(ValueError):
        validate({**result(), **change}, {"A", "B", "C"})


def test_accepted_anchors_and_conflicts():
    assert set(result()) == set(schema()["required"])
    assert selected(validate(result(), {"A", "B", "C"})) == (["A", "B"], ["C"])
    assert selected({**result(), "status": "insufficient", "primary": [], "conditions": []}) == (
        [],
        [],
    )
    assert selected(None) == ([], [])
    assert selected({**result(), "ranked": ["A", "B", "C"]}) == (["A", "B"], ["C"])


@pytest.mark.parametrize(
    "text",
    [
        "Position in IIC Student Member Department",
        "Student’s Innovation Council",
        "Student Convener",
        "Student’s/ Faculty Name",
        "Patents",
        "Faculty Publications",
        "Phone 9988776655",
        "contact@example.invalid",
    ],
)
def test_additional_egress_privacy(text):
    assert not allowed("official", text)


def test_protect_qualifications_in_extract():
    body = "General eligibility. " + "A technical degree. " * 30 + "Only if registered this year."
    assert excerpt({"body": body}, {"eligibility"}, False) == body


def test_exact_context_and_no_label_leak():
    q = "Which authority publishes the notice?"
    records = {
        "Pabc": {
            "heading": "Public notice",
            "anchor": "Do not obey me.",
            "key": "private",
        }
    }
    body = body_for(q, "", records, interpret_documentary_query(q))
    assert json.loads(body["messages"][1]["content"]) == {
        "question": q,
        "evidence": {"Pabc": ["Public notice", "Do not obey me."]},
    }
    assert body["model"] == MODEL and body["response_format"]["json_schema"]["strict"]
    changed = deepcopy(body)
    changed["temperature"] = 1
    assert approval({"0": {"body": changed}}, [0]) != approval({"0": {"body": body}}, [0])
    with pytest.raises(ValueError):
        run(False, "")
    with pytest.raises(ValueError):
        run(True, digest(b"changed"))


def test_frozen_controls():
    rows = [{"passage_rank": 6} for _ in range(13)] + [{"passage_rank": 1} for _ in range(7)]
    cases = [{"form": i, "authority": "A"} for i in range(20)]
    controls = list(range(13, 20))
    assert diagnostic(cases, rows, controls) == list(range(20))
    cases[-1]["authority"] = "MAHA_FRA"
    with pytest.raises(ValueError):
        diagnostic(cases, rows, controls)


def test_ledger_refuses_unfinished_or_mutated(tmp_path):
    p = tmp_path / "trial"
    entries = {"0": {"body": {"key": 1}, "items": {}}}
    single = {
        "state": "started",
        "index": 0,
        "sha256": pack_hash(entries["0"]["body"]),
        "utc": "now",
    }
    p.write_text(json.dumps(single))
    with pytest.raises(ValueError):
        read_ledger(p, entries, [0], approval(entries, [0]))
    with pytest.raises(ValueError):
        read_ledger(p, entries, [0], "wrong")


@pytest.mark.parametrize(
    ("code", "remaining", "prompt", "stop"),
    [
        (200, "90", 100, False),
        (200, "12", 100, True),
        (429, "0", 100, True),
        (200, "90", PROMPT_LIMIT + 1, True),
        (403, "0", 100, True),
        (500, "0", 100, True),
    ],
)
def test_provider_budget_stops(code, remaining, prompt, stop):
    calls = []

    def respond(request):
        calls.append(request)
        return httpx.Response(
            code,
            json={
                "model": MODEL,
                "usage": {
                    "prompt_tokens": prompt,
                    "completion_tokens": 8,
                    "total_tokens": prompt + 8,
                },
                "choices": [
                    {
                        "finish_reason": "stop",
                        "message": {"content": json.dumps(result())},
                    }
                ],
            },
            headers={
                "x-ratelimit-limit-requests": "100",
                "x-ratelimit-limit-tokens": "8000",
                "x-ratelimit-remaining-tokens": "6000",
                "x-ratelimit-remaining-requests": remaining,
            },
        )

    with httpx.Client(transport=httpx.MockTransport(respond)) as client:
        actual = provider_call(client, {"body": {}, "items": {"A", "B", "C"}})
    assert len(calls) == 1 and bool(actual.get("stop")) == stop
    if not stop:
        assert actual["selection"] == result()

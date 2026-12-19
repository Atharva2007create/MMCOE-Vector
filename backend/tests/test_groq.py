import json
from hashlib import sha256

import httpx
import pytest

from app.chat.contracts import Block
from app.chat.generation import ProviderUnavailable, order_evidence
from app.chat.groq import ENDPOINT, MODEL, GroqProvider, GroqSettings
from app.core.settings import Settings

APP_CONTEXT = json.dumps(
    {
        "response_language": "mr",
        "response_script": "native",
        "evidence": [{"id": "E0", "text": "मंजूर"}],
    }
)


def candidate(ledger, reply, *, approved_context=APP_CONTEXT, confirmed=True, **options):
    settings = {
        "groq_api_key": "test-credential",
        "groq_private_max_requests": 2,
        "groq_private_token_budget": 7000,
        **options,
    }
    reviewed = frozenset([sha256(approved_context.encode()).hexdigest()])
    return GroqProvider(
        GroqSettings(**settings),
        ledger,
        reviewed,
        confirmed_private_unbilled=confirmed,
        transport=httpx.MockTransport(reply),
    )


def response(content, *, model=MODEL, finish="stop"):
    return httpx.Response(
        200,
        json={
            "model": model,
            "choices": [
                {"message": {"content": content, "reasoning": "hidden"}, "finish_reason": finish}
            ],
            "usage": {"total_tokens": 322, "completion_tokens_details": {"reasoning_tokens": 32}},
        },
    )


def test_groq_uses_shared_dotenv_with_zero_budgets(tmp_path, monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.delenv("GROQ_PRIVATE_MAX_REQUESTS", raising=False)
    monkeypatch.delenv("GROQ_PRIVATE_TOKEN_BUDGET", raising=False)
    dotenv = tmp_path / ".env"
    dotenv.write_text("APP_ENV=test\nGROQ_API_KEY=fixture-token\n")
    settings = GroqSettings(_env_file=dotenv)
    assert settings.groq_api_key is not None
    assert settings.groq_private_max_requests == settings.groq_private_token_budget == 0
    assert "fixture-token" not in repr(settings)


@pytest.mark.parametrize(
    ("script", "script_label", "approved_text", "model_text", "expected_status"),
    [
        ("native", "Devanagari", "मंजूर", "मंजूर", "validated_generation"),
        ("native", "Devanagari", "मंजूर", "मंजूर 2028", "invalid_output"),
        ("roman", "Latin", "manjur", "manjur", "validated_generation"),
    ],
)
def test_groq_private_contract_checks_exact_claims_and_backend_citations(
    tmp_path, script, script_label, approved_text, model_text, expected_status
):
    citation = "official"
    block = Block(kind="documentary", text=approved_text, citations=[citation])
    context = json.dumps(
        {
            "instruction_version": "phase3-v1",
            "intents": [],
            "limitations": [],
            "response_language": "mr",
            "response_script": script,
            "evidence": [
                {"id": "E0", "kind": "documentary", "text": approved_text, "citations": [citation]}
            ],
        },
        ensure_ascii=False,
    )

    def reply(request):
        assert str(request.url) == ENDPOINT
        assert request.headers["Authorization"] == "Bearer test-credential"
        payload = json.loads(request.content)
        assert payload["model"] == MODEL and payload["reasoning_effort"] == "medium"
        assert payload["temperature"] == 0
        assert (
            f"Marathi text in its supplied {script_label} script"
            in payload["messages"][0]["content"]
        )
        assert payload["messages"][1]["content"] == context
        schema = payload["response_format"]["json_schema"]
        assert schema["strict"] is True
        assert schema["schema"]["properties"]["claims"]["items"]["properties"]["evidence_id"][
            "enum"
        ] == ["E0"]
        return response(json.dumps({"claims": [{"evidence_id": "E0", "text": model_text}]}))

    ledger = tmp_path / "requests.jsonl"
    provider = candidate(ledger, reply, approved_context=context)
    rendered, status, count, tokens = order_evidence(
        [block],
        provider,
        Settings(llm_max_calls_per_request=1),
        response_language="mr",
        response_script=script,
    )
    assert status == expected_status and (count, tokens) == (1, 322)
    assert rendered[0].kind == (
        "model_summary" if status == "validated_generation" else "documentary"
    )
    assert rendered[0].citations == [citation]
    assert "hidden" not in ledger.read_text() and "test-credential" not in ledger.read_text()
    events = [json.loads(line) for line in ledger.read_text().splitlines()]
    assert [e["state"] for e in events] == ["started", "finished"]
    assert events[1]["reasoning_tokens"] == 32


@pytest.mark.parametrize(
    ("options", "context", "expected"),
    [
        ({"confirmed": False}, APP_CONTEXT, "groq_private_free_plan_unconfirmed"),
        ({"groq_api_key": None}, APP_CONTEXT, "groq_credentials_unavailable"),
        ({}, "unreviewed", "groq_context_unapproved"),
        ({"groq_private_max_requests": 0}, APP_CONTEXT, "groq_request_limit"),
        ({"groq_private_token_budget": 0}, APP_CONTEXT, "groq_token_limit"),
    ],
)
def test_groq_blocks_unapproved_egress(tmp_path, options, context, expected):
    ledger = tmp_path / "requests.jsonl"
    provider = candidate(ledger, lambda _: pytest.fail("Unexpected external request"), **options)
    with pytest.raises(ProviderUnavailable, match=expected):
        provider.generate(context)
    assert not ledger.exists()


@pytest.mark.parametrize("status", [401, 402, 403, 429, 503])
def test_groq_records_http_failure_once(tmp_path, status):
    calls = []

    def reply(request):
        calls.append(request.url)
        return httpx.Response(status, headers={"Retry-After": "120"})

    ledger = tmp_path / "requests.jsonl"
    provider = candidate(ledger, reply)
    with pytest.raises(ProviderUnavailable, match=f"groq_http_{status}"):
        provider.generate(APP_CONTEXT)
    with pytest.raises(ProviderUnavailable, match="groq_request_limit|groq_cooldown"):
        provider.generate(APP_CONTEXT)
    assert len(calls) == 1
    assert json.loads(ledger.read_text().splitlines()[-1])["rate_limits"] == {"retry-after": "120"}


@pytest.mark.parametrize(
    ("reply", "expected"),
    [
        (lambda _: response(""), "groq_invalid_output"),
        (lambda _: response("{}"), "groq_invalid_output"),
        (
            lambda _: response('{"claims":[{"evidence_id":"E5","text":"wrong"}]}'),
            "groq_invalid_output",
        ),
        (lambda _: response("{}", model="different-model"), "groq_invalid_output"),
        (lambda _: response("{}", finish="length"), "groq_invalid_output"),
    ],
)
def test_groq_rejects_invalid_or_incomplete_output(tmp_path, reply, expected):
    provider = candidate(tmp_path / "requests.jsonl", reply)
    with pytest.raises(ProviderUnavailable, match=expected):
        provider.generate(APP_CONTEXT)


@pytest.mark.parametrize(
    ("error", "expected"),
    [(httpx.ReadTimeout, "groq_timeout"), (httpx.ConnectError, "groq_transport_error")],
)
def test_groq_handles_transport_exceptions(tmp_path, error, expected):
    def reply(request):
        raise error("Test transport failure", request=request)

    ledger = tmp_path / "requests.jsonl"
    provider = candidate(ledger, reply)
    with pytest.raises(ProviderUnavailable, match=expected):
        provider.generate(APP_CONTEXT)
    assert json.loads(ledger.read_text().splitlines()[-1])["error"] == expected


def test_groq_cannot_reuse_persistent_ledger(tmp_path):
    ledger = tmp_path / "requests.jsonl"
    ledger.write_text('{"state":"started"}\n')
    provider = candidate(ledger, lambda _: pytest.fail("Unexpected external request"))
    with pytest.raises(ProviderUnavailable, match="groq_ledger_error"):
        provider.generate(APP_CONTEXT)

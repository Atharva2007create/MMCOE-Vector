"""Offline SDK wire-contract and application boundary tests."""

import json

import httpx
import pytest
from fastapi.testclient import TestClient
from google.auth.exceptions import DefaultCredentialsError
from google.oauth2.credentials import Credentials

from app.chat import gemini
from app.chat.contracts import Block
from app.chat.generation import SUMMARY_PROMPT, order_evidence
from app.core.settings import Settings
from app.main import create_app


@pytest.fixture
def carbon(monkeypatch):
    client = gemini.genai.Client
    calls = []
    fixture = {
        "status": 200,
        "reason": "STOP",
        "version": gemini.MODEL,
        "answer": '{"claims":[{"evidence_id":"E0","text":"मंजूर शुल्क ₹१०० आहे."}]}',
    }

    def respond(request):
        calls.append(request)
        if fixture["status"] != 200:
            return httpx.Response(fixture["status"], json={"error": {"message": "private payload"}})
        return httpx.Response(
            200,
            json={
                "modelVersion": fixture["version"],
                "candidates": [
                    {
                        "finishReason": fixture["reason"],
                        "content": {
                            "role": "model",
                            "parts": [
                                {"text": "hidden reasoning", "thought": True},
                                {"text": fixture["answer"]},
                            ],
                        },
                    }
                ],
                "usageMetadata": {
                    "promptTokenCount": 156,
                    "candidatesTokenCount": 24,
                    "thoughtsTokenCount": 82,
                    "totalTokenCount": 262,
                },
            },
        )

    def mock_client(**kwargs):
        kwargs["http_options"].client_args["transport"] = httpx.MockTransport(respond)
        return client(**kwargs)

    # A non-expiring synthetic token goes only to the local MockTransport.
    monkeypatch.setattr(
        gemini.google.auth, "default", lambda **_: (Credentials("synthetic-token"), None)
    )
    monkeypatch.setattr(gemini.genai, "Client", mock_client)
    settings = gemini.CarbonSettings(
        google_cloud_project="synthetic-project",
        google_cloud_location="global",
        gemini_max_requests=1,
        gemini_budget_cents=5,
    )
    transport = gemini.CarbonTransport(settings)
    return gemini.CarbonProvider(transport), calls, fixture


def test_cloud_carbon_wire_contract_and_exact_extractive_validation(carbon):
    provider, calls, _ = carbon
    block = Block(kind="fee", text="मंजूर शुल्क ₹१०० आहे.", citations=["S1"])
    settings = Settings(llm_provider="gemini", llm_max_calls_per_request=1)
    output, status, attempts, tokens = order_evidence(
        [block], provider, settings, response_language="mr"
    )
    assert (status, attempts, tokens) == ("validated_generation", 1, 262)
    assert output[0].text == block.text and output[0].citations == ["S1"]
    (request,) = calls
    assert request.url.host == "aiplatform.googleapis.com"
    assert request.url.path.endswith(
        "/locations/global/publishers/google/models/gemini-4-carbon:generateContent"
    )
    body = json.loads(request.content)
    config = body["generationConfig"]
    assert config["thinkingConfig"] == {"include_thoughts": False, "thinking_level": "MEDIUM"}
    assert config["responseMimeType"] == "application/json"
    claim_schema = config["responseJsonSchema"]["properties"]["claims"]["items"]
    assert claim_schema["properties"]["evidence_id"]["enum"] == ["E0"]
    assert config["maxOutputTokens"] == 1024
    assert body["systemInstruction"]["parts"][0]["text"] == (
        f"{SUMMARY_PROMPT} Copy the approved Marathi text in its supplied native script."
    )
    payload = json.loads(body["contents"][0]["parts"][0]["text"])
    assert payload["evidence"] == [
        {"id": "E0", "kind": "fee", "text": block.text, "citations": ["S1"]}
    ]
    assert "question" not in payload and "tools" not in body

    assert order_evidence([block], provider, settings)[1] == "provider_unavailable"
    assert len(calls) == 1


@pytest.mark.parametrize(
    ("fixture_update", "reason"),
    [
        ({"status": 401}, "credentials_invalid"),
        ({"status": 403}, "access_denied"),
        ({"status": 404}, "model_or_region_unavailable"),
        ({"status": 429}, "quota_or_rate_limit"),
        ({"reason": "SAFETY"}, "blocked_or_incomplete"),
        ({"reason": "MAX_TOKENS"}, "output_limit"),
        ({"version": "gemini-4-carbon-cyber-permissive"}, "unexpected_model"),
    ],
)
def test_unusable_responses_are_sanitised_and_not_retried(carbon, fixture_update, reason):
    provider, calls, fixture = carbon
    fixture.update(fixture_update)
    with pytest.raises(gemini.CarbonUnavailable, match=f"^{reason}$") as failure:
        provider.transport.generate("public", "Synthetic test", {"type": "object"})
    assert len(calls) == 1
    if fixture_update.get("reason"):
        assert failure.value.usage.thinking_tokens == 82
        assert failure.value.usage.estimated_micro_usd == 2744
        assert failure.value.usage.output == ""


def test_missing_adc_and_exhausted_budget_prevent_sdk_requests(carbon, monkeypatch):
    provider, calls, _ = carbon

    def no_credentials(**kwargs):
        raise DefaultCredentialsError("secret path")

    monkeypatch.setattr(gemini.google.auth, "default", no_credentials)
    for expected in ("credentials_unavailable", "budget_exhausted"):
        with pytest.raises(gemini.CarbonUnavailable, match=f"^{expected}$"):
            provider.transport.generate("public", "Synthetic test", {"type": "object"})
    assert not calls


def test_admissions_http_app_never_constructs_hosted_provider(carbon):
    _, calls, _ = carbon
    with TestClient(create_app(Settings(llm_provider="gemini"))) as client:
        assert client.get("/api/v1/chat/status").json()["generation"] == "provider_ineligible"
        assert client.app.state.chat.provider is None
    assert not calls


def test_carbon_evidence_order_keeps_the_existing_id_contract(carbon):
    extractive, calls, fixture = carbon
    fixture["answer"] = '{"evidence_ids":["E1"]}'
    provider = gemini.CarbonEvidenceOrderProvider(extractive.transport)
    blocks = [
        Block(kind="fee", text="First published amount", citations=["S1"]),
        Block(kind="fee", text="Second published amount", citations=["S2"]),
    ]
    ordered, status, attempts, _ = order_evidence(blocks, provider, Settings())
    assert (status, attempts) == ("validated", 1)
    assert ordered == blocks[::-1]
    body = json.loads(calls[0].content)
    assert body["systemInstruction"]["parts"][0]["text"] == gemini.SYSTEM_PROMPT

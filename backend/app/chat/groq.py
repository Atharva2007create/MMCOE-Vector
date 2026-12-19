"""Groq adapter restricted to individually approved private evaluation fixtures."""

import json
from datetime import UTC, datetime
from hashlib import sha256
from pathlib import Path
from threading import Lock
from time import monotonic

import httpx
from pydantic import Field, SecretStr, ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict

from .contracts import GeneratedSummary
from .generation import SUMMARY_PROMPT, ExtractiveProvider, PlanResult, ProviderUnavailable

MODEL = "openai/gpt-oss-120b"
ENDPOINT = "https://api.groq.com/openai/v1/chat/completions"
TOKEN_CAP = 1024
TIMEOUT_SECONDS = 36
MIN_START_INTERVAL = 21
PRIVATE_START_INTERVAL = 31
PRIVATE_ATTEMPT_TOKEN_LIMIT = 3000
QUOTA_HEADERS = (
    "retry-after",
    "x-ratelimit-limit-requests",
    "x-ratelimit-limit-tokens",
    "x-ratelimit-remaining-requests",
    "x-ratelimit-remaining-tokens",
    "x-ratelimit-reset-requests",
    "x-ratelimit-reset-tokens",
)


class GroqSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_ignore_empty=True, hide_input_in_errors=True, extra="ignore"
    )

    groq_api_key: SecretStr | None = None
    groq_private_max_requests: int = Field(0, ge=0, le=12)
    groq_private_token_budget: int = Field(0, ge=0, le=40000)


def request_body(system: str, context: str, schema: dict, name: str) -> dict:
    return {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": context},
        ],
        "max_completion_tokens": TOKEN_CAP,
        "reasoning_effort": "low",
        "response_format": {
            "type": "json_schema",
            "json_schema": {"name": name, "strict": True, "schema": schema},
        },
    }


def quota_headers(response: httpx.Response) -> dict:
    return {name: response.headers[name] for name in QUOTA_HEADERS if name in response.headers}


def summary_schema(evidence_ids: list[str]) -> dict:
    claim = {
        "type": "object",
        "additionalProperties": False,
        "required": ["evidence_id", "text"],
        "properties": {
            "evidence_id": {"type": "string", "enum": evidence_ids},
            "text": {"type": "string"},
        },
    }
    return {
        "type": "object",
        "additionalProperties": False,
        "required": ["claims"],
        "properties": {
            "claims": {"type": "array", "minItems": 1, "maxItems": 1, "items": claim},
        },
    }


class GroqProvider(ExtractiveProvider):
    """Uses the existing extractive contract and requires an exact per-payload egress approval."""

    def __init__(
        self,
        settings: GroqSettings,
        ledger: Path,
        reviewed_contexts: frozenset[str],
        *,
        confirmed_private_unbilled: bool = False,
        transport: httpx.BaseTransport | None = None,
    ):
        self.settings = settings
        self.ledger = ledger
        self.reviewed_contexts = reviewed_contexts
        self.confirmed_private_unbilled = confirmed_private_unbilled
        self.transport = transport
        self.lock = Lock()
        self.requests = 0
        self.reserved_tokens = 0
        self.last_start = float("-inf")
        self.stopped = False

    def generate(self, context: str) -> PlanResult:
        if not self.confirmed_private_unbilled:
            raise ProviderUnavailable("groq_private_free_plan_unconfirmed")
        key = self.settings.groq_api_key
        if not key or not key.get_secret_value().strip():
            raise ProviderUnavailable("groq_credentials_unavailable")
        if sha256(context.encode()).hexdigest() not in self.reviewed_contexts:
            raise ProviderUnavailable("groq_context_unapproved")
        request = json.loads(context)
        identifiers = [item["id"] for item in request["evidence"]]
        language = {"hi": "Hindi", "mr": "Marathi"}.get(request.get("response_language"), "English")
        script = (
            "Latin"
            if language == "English" or request.get("response_script") == "roman"
            else "Devanagari"
        )
        system = (
            f"{SUMMARY_PROMPT} Copy the approved {language} text in its supplied {script} script."
        )
        body = request_body(system, context, summary_schema(identifiers), "grounded_summary")
        body.update(reasoning_effort="medium", temperature=0)
        # Reserve input bytes and framing as an upper-bound estimate plus the completion cap.
        reservation = len(json.dumps(body, ensure_ascii=False).encode()) + 256 + TOKEN_CAP
        if reservation > PRIVATE_ATTEMPT_TOKEN_LIMIT:
            raise ProviderUnavailable("groq_input_limit")
        if not self.lock.acquire(blocking=False):
            raise ProviderUnavailable("groq_busy")
        try:
            if self.stopped or self.requests >= self.settings.groq_private_max_requests:
                raise ProviderUnavailable("groq_request_limit")
            if self.reserved_tokens + reservation > self.settings.groq_private_token_budget:
                raise ProviderUnavailable("groq_token_limit")
            if monotonic() - self.last_start < PRIVATE_START_INTERVAL:
                raise ProviderUnavailable("groq_cooldown")
            # A new session cannot reuse a ledger after an interruption or a quota stop.
            with self.ledger.open("a" if self.requests else "x", encoding="utf-8") as log:
                self.requests += 1
                self.reserved_tokens += reservation
                self.last_start = monotonic()
                attempt = {"attempt": self.requests, "sent_at": datetime.now(UTC).isoformat()}
                log.write(
                    json.dumps({**attempt, "state": "started", "reserved_tokens": reservation})
                    + "\n"
                )
                log.flush()
                try:
                    return self._complete(body, identifiers, key, attempt)
                finally:
                    attempt["duration_ms"] = round((monotonic() - self.last_start) * 1000, 2)
                    log.write(json.dumps({**attempt, "state": "finished"}) + "\n")
        except OSError:
            self.stopped = True
            raise ProviderUnavailable("groq_ledger_error") from None
        finally:
            self.lock.release()

    def _complete(self, body, identifiers, key, attempt) -> PlanResult:
        try:
            with httpx.Client(
                timeout=TIMEOUT_SECONDS,
                transport=self.transport,
                trust_env=False,
                follow_redirects=False,
            ) as client:
                response = client.post(
                    ENDPOINT,
                    json=body,
                    headers={"Authorization": f"Bearer {key.get_secret_value()}"},
                )
        except httpx.TimeoutException:
            attempt["error"] = "groq_timeout"
            raise ProviderUnavailable("groq_timeout") from None
        except httpx.HTTPError:
            attempt["error"] = "groq_transport_error"
            raise ProviderUnavailable("groq_transport_error") from None
        attempt.update(http_status=response.status_code, rate_limits=quota_headers(response))
        if response.status_code != 200:
            if response.status_code in {400, 401, 402, 403, 404, 429}:
                self.stopped = True
            reason = f"groq_http_{response.status_code}"
            attempt["error"] = reason
            raise ProviderUnavailable(reason)
        try:
            envelope = response.json()
            if envelope["model"] != MODEL:
                self.stopped = True
                raise ValueError
            choices = envelope["choices"]
            if len(choices) != 1 or choices[0]["finish_reason"] != "stop":
                raise ValueError
            usage = envelope["usage"]
            tokens = usage["total_tokens"]
            if type(tokens) is not int or tokens < 0:
                raise ValueError
            attempt["total_tokens"] = tokens
            details = usage.get("completion_tokens_details")
            usage_fields = {
                "prompt_tokens": usage.get("prompt_tokens"),
                "completion_tokens": usage.get("completion_tokens"),
                "reasoning_tokens": details.get("reasoning_tokens")
                if isinstance(details, dict)
                else None,
            }
            attempt.update(
                {name: count for name, count in usage_fields.items() if type(count) is int}
            )
            output = choices[0]["message"]["content"]
            claims = GeneratedSummary.model_validate_json(output).claims
            if len(claims) != 1 or claims[0].evidence_id not in identifiers:
                raise ValueError
        except (IndexError, KeyError, TypeError, ValidationError, ValueError):
            attempt["error"] = "groq_invalid_output"
            raise ProviderUnavailable("groq_invalid_output") from None
        return PlanResult(output, tokens)

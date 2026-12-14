"""Google Cloud transport for isolated, operator-authorised public-evidence evaluations."""

import json
import re
from dataclasses import dataclass, replace
from threading import BoundedSemaphore, Lock
from typing import Literal

import google.auth
import httpx
from google import genai
from google.auth.exceptions import GoogleAuthError
from google.genai import errors, types
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

from .contracts import ProviderPlan
from .generation import (
    SUMMARY_PROMPT,
    SYSTEM_PROMPT,
    ExtractiveProvider,
    PlanResult,
    ProviderUnavailable,
)

MODEL = "gemini-4-carbon"
# US cents per million tokens, December 2026 standard list price. Use uncached input rates.
RATES = {"global": (400, 2000), "us": (440, 2200), "eu": (440, 2200)}


class CarbonSettings(BaseSettings):
    model_config = SettingsConfigDict(env_ignore_empty=True, hide_input_in_errors=True)

    google_cloud_project: str = Field(pattern=r"^[a-z][a-z0-9-]{4,28}[a-z0-9]$|^[0-9]{6,20}$")
    google_cloud_location: Literal["global", "us", "eu"] = "global"
    gemini_model: Literal["gemini-4-carbon"] = MODEL
    gemini_thinking_level: Literal["LOW", "MEDIUM", "HIGH"] = "MEDIUM"
    gemini_timeout_seconds: float = Field(36, ge=1, le=60)
    gemini_max_input_tokens: int = Field(5000, ge=512, le=5000)
    gemini_max_output_tokens: int = Field(1024, ge=128, le=4096)
    gemini_concurrency: int = Field(1, ge=1, le=2)
    gemini_max_requests: int = Field(0, ge=0, le=20)
    gemini_budget_cents: int = Field(0, ge=0, le=100)


@dataclass(frozen=True)
class CarbonResult(PlanResult):
    model_version: str | None = None
    input_tokens: int | None = None
    output_tokens: int | None = None
    thinking_tokens: int | None = None
    estimated_micro_usd: int | None = None


class CarbonUnavailable(ProviderUnavailable):
    """Contains an allowlisted error reason and, when available, usage for the failed attempt."""

    def __init__(self, reason, usage=None):
        super().__init__(reason)
        self.usage = usage


def provider_error(exc):
    code = getattr(exc, "code", None)
    if isinstance(exc, httpx.TimeoutException) or code == 504:
        return "timeout"
    return {
        400: "request_rejected",
        401: "credentials_invalid",
        403: "access_denied",
        404: "model_or_region_unavailable",
        429: "quota_or_rate_limit",
    }.get(code, "transport_error")


class CarbonTransport:
    def __init__(self, settings: CarbonSettings):
        self.settings = settings
        self.slots = BoundedSemaphore(settings.gemini_concurrency)
        self.lock = Lock()
        self.requests = 0
        self.reserved_micro_usd = 0

    def cost(self, input_tokens, output_tokens):
        # RATES are in cents per million tokens. Round up to whole microdollars.
        input_rate, output_rate = RATES[self.settings.google_cloud_location]
        return (input_tokens * input_rate + output_tokens * output_rate + 99) // 100

    def generate(self, context: str, system: str, schema: dict) -> CarbonResult:
        s = self.settings
        config = types.GenerateContentConfig(
            system_instruction=system,
            response_mime_type="application/json",
            response_json_schema=schema,
            max_output_tokens=s.gemini_max_output_tokens,
            thinking_config=types.ThinkingConfig(
                thinking_level=s.gemini_thinking_level, include_thoughts=False
            ),
            automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
        )
        # Reserve a conservative text-only estimate including schema, system and framing.
        input_estimate = (
            len(context.encode("utf-8"))
            + len(config.model_dump_json(exclude_none=True).encode("utf-8"))
            + 256
        )
        if input_estimate > s.gemini_max_input_tokens:
            raise CarbonUnavailable("input_limit")
        if not self.slots.acquire(blocking=False):
            raise CarbonUnavailable("busy")
        try:
            reserve = self.cost(s.gemini_max_input_tokens, s.gemini_max_output_tokens)
            with self.lock:
                if (
                    self.requests >= s.gemini_max_requests
                    or self.reserved_micro_usd + reserve > s.gemini_budget_cents * 10_000
                ):
                    raise CarbonUnavailable("budget_exhausted")
                # A failed or timed-out request may still be billable. Never refund a slot.
                self.requests += 1
                self.reserved_micro_usd += reserve

            try:
                credentials, _ = google.auth.default(
                    scopes=["https://www.googleapis.com/auth/cloud-platform"]
                )
            except GoogleAuthError:
                raise CarbonUnavailable("credentials_unavailable") from None
            try:
                with genai.Client(
                    enterprise=True,
                    project=s.google_cloud_project,
                    location=s.google_cloud_location,
                    credentials=credentials,
                    http_options=types.HttpOptions(
                        api_version="v1",
                        timeout=int(s.gemini_timeout_seconds * 1000),
                        retry_options=types.HttpRetryOptions(attempts=1),
                        client_args={"follow_redirects": False},
                    ),
                ) as client:
                    response = client.models.generate_content(
                        model=s.gemini_model, contents=context, config=config
                    )
            except (errors.APIError, httpx.HTTPError, GoogleAuthError) as exc:
                reason = (
                    "credentials_invalid"
                    if isinstance(exc, GoogleAuthError)
                    else provider_error(exc)
                )
                raise CarbonUnavailable(reason) from None

            metadata = response.usage_metadata
            prompt = metadata.prompt_token_count if metadata else None
            output = metadata.candidates_token_count if metadata else None
            thinking = metadata.thoughts_token_count if metadata else None
            total = (metadata.total_token_count or 0) if metadata else 0
            billed_output = max((output or 0) + (thinking or 0), total - (prompt or 0))
            usage = CarbonResult(
                "",
                total,
                response.model_version,
                prompt,
                output,
                thinking,
                self.cost(prompt, billed_output) if prompt is not None else None,
            )
            candidates = response.candidates or []
            if len(candidates) != 1 or candidates[0].finish_reason != types.FinishReason.STOP:
                reason = (
                    "output_limit"
                    if candidates and candidates[0].finish_reason == types.FinishReason.MAX_TOKENS
                    else "blocked_or_incomplete"
                )
                raise CarbonUnavailable(reason, usage)
            version = usage.model_version
            if version and version != MODEL and not re.fullmatch(rf"{MODEL}-[0-9-]+", version):
                raise CarbonUnavailable("unexpected_model", usage)
            output_text = response.text
            if not output_text or not output_text.strip():
                raise CarbonUnavailable("missing_output", usage)
            return replace(usage, output=output_text)
        finally:
            self.slots.release()


class CarbonProvider(ExtractiveProvider):
    def __init__(self, transport: CarbonTransport):
        self.transport = transport

    def generate(self, context: str) -> PlanResult:
        request = json.loads(context)
        language = {"hi": "Hindi", "mr": "Marathi"}.get(request.get("response_language"), "English")
        script = request.get("response_script", "native")
        schema = {
            "type": "object",
            "additionalProperties": False,
            "required": ["claims"],
            "properties": {
                "claims": {
                    "type": "array",
                    "minItems": 1,
                    "maxItems": 1,
                    "items": {
                        "type": "object",
                        "additionalProperties": False,
                        "required": ["evidence_id", "text"],
                        "properties": {
                            "evidence_id": {
                                "type": "string",
                                "enum": [item["id"] for item in request["evidence"]],
                            },
                            "text": {"type": "string"},
                        },
                    },
                },
            },
        }
        # Exact text/ID binding, numbers and citations are still checked by validated_summary.
        return self.transport.generate(
            context,
            f"{SUMMARY_PROMPT} Copy the approved {language} text in its supplied {script} script.",
            schema,
        )


class CarbonEvidenceOrderProvider:
    """Private equivalent of the previous local evidence-ID selector."""

    def __init__(self, transport: CarbonTransport):
        self.transport = transport

    def generate(self, context: str) -> PlanResult:
        return self.transport.generate(context, SYSTEM_PROMPT, ProviderPlan.model_json_schema())

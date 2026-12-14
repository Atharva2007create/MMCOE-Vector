"""Google Gemini Developer API transport for isolated, operator-authorised public-evidence evaluations."""

import json
import re
from dataclasses import dataclass, replace
from threading import BoundedSemaphore, Lock
from typing import Literal

import httpx
from google import genai
from google.genai import errors, types
from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

from .contracts import ProviderPlan
from .generation import (
    SUMMARY_PROMPT,
    SYSTEM_PROMPT,
    ExtractiveProvider,
    PlanResult,
    ProviderUnavailable,
)

MODEL = "gemini-4-hydrogen"
DEVELOPER_API = "https://generativelanguage.googleapis.com/"


class HydrogenSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_ignore_empty=True, hide_input_in_errors=True, extra="ignore"
    )

    mmcoe_hydrogen_free_tier_api_key: SecretStr | None = None
    gemini_model: Literal["gemini-4-hydrogen"] = MODEL
    gemini_thinking_level: Literal["LOW", "MEDIUM", "HIGH"] = "MEDIUM"
    gemini_timeout_seconds: float = Field(55, ge=1, le=60)
    gemini_max_input_tokens: int = Field(5000, ge=512, le=5000)
    gemini_max_output_tokens: int = Field(1024, ge=128, le=4096)
    gemini_concurrency: int = Field(1, ge=1, le=2)
    gemini_max_requests: int = Field(0, ge=0, le=20)


@dataclass(frozen=True)
class HydrogenResult(PlanResult):
    model_version: str | None = None
    input_tokens: int | None = None
    output_tokens: int | None = None
    thinking_tokens: int | None = None


class HydrogenUnavailable(ProviderUnavailable):
    """Contains an allowlisted error reason and, when available, usage for the failed attempt."""

    def __init__(self, reason, usage=None, *, http_status=None, error_type=None):
        super().__init__(reason)
        self.usage = usage
        self.http_status = http_status
        self.error_type = error_type


def provider_error(exc):
    code = getattr(exc, "code", None)
    if isinstance(exc, httpx.TimeoutException):
        return "timeout"
    if isinstance(exc, (httpx.NetworkError, httpx.RemoteProtocolError)):
        return "connection_interrupted"
    return {
        400: "request_rejected",
        401: "credentials_invalid",
        403: "access_denied",
        404: "model_or_region_unavailable",
        429: "quota_or_rate_limit",
        500: "provider_internal",
        502: "provider_bad_gateway",
        503: "provider_unavailable",
        504: "provider_deadline",
    }.get(code, "transport_error")


class HydrogenTransport:
    def __init__(
        self, settings: HydrogenSettings, *, confirmed_unbilled_adult_project: bool = False
    ):
        self.settings = settings
        self.confirmed_unbilled_adult_project = confirmed_unbilled_adult_project
        self.slots = BoundedSemaphore(settings.gemini_concurrency)
        self.lock = Lock()
        self.requests = 0
        self.quota_exhausted = False

    def generate(self, context: str, system: str, schema: dict) -> HydrogenResult:
        s = self.settings
        if not self.confirmed_unbilled_adult_project:
            raise HydrogenUnavailable("unbilled_adult_project_unconfirmed")
        key = s.mmcoe_hydrogen_free_tier_api_key
        if not key or not key.get_secret_value().strip():
            raise HydrogenUnavailable("credentials_unavailable")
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
        # Bound the text-only input estimate including schema, system and framing.
        input_estimate = (
            len(context.encode("utf-8"))
            + len(config.model_dump_json(exclude_none=True).encode("utf-8"))
            + 256
        )
        if input_estimate > s.gemini_max_input_tokens:
            raise HydrogenUnavailable("input_limit")
        if not self.slots.acquire(blocking=False):
            raise HydrogenUnavailable("busy")
        try:
            with self.lock:
                if self.quota_exhausted:
                    raise HydrogenUnavailable("quota_or_rate_limit")
                if self.requests >= s.gemini_max_requests:
                    raise HydrogenUnavailable("request_limit")
                self.requests += 1
            try:
                with genai.Client(
                    enterprise=False,
                    api_key=key.get_secret_value(),
                    http_options=types.HttpOptions(
                        api_version="v1beta",
                        base_url=DEVELOPER_API,
                        timeout=int(s.gemini_timeout_seconds * 1000),
                        retry_options=types.HttpRetryOptions(attempts=1),
                        client_args={"follow_redirects": False},
                    ),
                ) as client:
                    response = client.models.generate_content(
                        model=s.gemini_model, contents=context, config=config
                    )
            except (errors.APIError, httpx.HTTPError) as exc:
                reason = provider_error(exc)
                if reason == "quota_or_rate_limit":
                    with self.lock:
                        self.quota_exhausted = True
                raise HydrogenUnavailable(
                    reason,
                    http_status=getattr(exc, "code", None),
                    error_type=type(exc).__name__,
                ) from None

            metadata = response.usage_metadata
            prompt = metadata.prompt_token_count if metadata else None
            output = metadata.candidates_token_count if metadata else None
            thinking = metadata.thoughts_token_count if metadata else None
            total = (metadata.total_token_count or 0) if metadata else 0
            usage = HydrogenResult(
                "",
                total,
                response.model_version,
                prompt,
                output,
                thinking,
            )
            candidates = response.candidates or []
            if len(candidates) != 1 or candidates[0].finish_reason != types.FinishReason.STOP:
                reason = (
                    "output_limit"
                    if candidates and candidates[0].finish_reason == types.FinishReason.MAX_TOKENS
                    else "blocked_or_incomplete"
                )
                raise HydrogenUnavailable(reason, usage)
            version = usage.model_version
            if version and version != MODEL and not re.fullmatch(rf"{MODEL}-[0-9-]+", version):
                raise HydrogenUnavailable("unexpected_model", usage)
            output_text = response.text
            if not output_text or not output_text.strip():
                raise HydrogenUnavailable("missing_output", usage)
            return replace(usage, output=output_text)
        finally:
            self.slots.release()


class HydrogenProvider(ExtractiveProvider):
    def __init__(self, transport: HydrogenTransport):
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


class HydrogenEvidenceOrderProvider:
    """Private equivalent of the previous local evidence-ID selector."""

    def __init__(self, transport: HydrogenTransport):
        self.transport = transport

    def generate(self, context: str) -> PlanResult:
        return self.transport.generate(context, SYSTEM_PROMPT, ProviderPlan.model_json_schema())

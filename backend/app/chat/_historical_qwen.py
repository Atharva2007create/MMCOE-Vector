"""Phase 3–7 historical evaluation only. The HTTP application never imports this module."""

import json

import httpx

from .generation import SUMMARY_PROMPT, ExtractiveProvider, PlanResult, ProviderUnavailable


class LlamaCppProvider(ExtractiveProvider):
    """OpenAI-compatible llama.cpp on a fixed local endpoint with tools disabled."""

    def __init__(self, settings):
        self.settings = settings

    def generate(self, context):
        settings = self.settings
        if settings.llm_model != "qwen2.5-1.5b-instruct-q4_k_m":
            raise ProviderUnavailable
        request = json.loads(context)
        choices = request["evidence"]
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
                        "anyOf": [
                            {
                                "type": "object",
                                "additionalProperties": False,
                                "required": ["evidence_id", "text"],
                                "properties": {
                                    "evidence_id": {"const": item["id"]},
                                    "text": {"const": item["text"]},
                                },
                            }
                            for item in choices
                        ],
                    },
                },
            },
        }
        with httpx.Client(timeout=settings.llm_timeout_seconds, trust_env=False) as client:
            response = client.post(
                "http://127.0.0.1:8088/v1/chat/completions",
                json={
                    "model": settings.llm_model,
                    "messages": [
                        {
                            "role": "system",
                            "content": f"{SUMMARY_PROMPT} Copy the approved {language} text in its supplied {script} script.",
                        },
                        {"role": "user", "content": context},
                    ],
                    "response_format": {
                        "type": "json_schema",
                        "json_schema": {
                            "name": "mmcoe_summary",
                            "strict": True,
                            "schema": schema,
                        },
                    },
                    "temperature": 0,
                    "max_tokens": settings.llm_max_output_tokens,
                    "stream": False,
                },
            )
            response.raise_for_status()
        value = response.json()
        if value.get("model") != settings.llm_model:
            raise ProviderUnavailable
        return PlanResult(
            value["choices"][0]["message"]["content"], value.get("usage", {}).get("total_tokens", 0)
        )

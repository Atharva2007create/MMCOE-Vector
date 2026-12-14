"""Run a single approved Carbon evaluation on the frozen public-evidence fixtures."""

import argparse
import json
from dataclasses import asdict
from pathlib import Path
from statistics import median
from time import perf_counter

from app.chat.contracts import Block
from app.chat.gemini import (
    MODEL,
    CarbonProvider,
    CarbonSettings,
    CarbonTransport,
    CarbonUnavailable,
)
from app.chat.generation import order_evidence
from app.core.settings import Settings
from app.ingestion.__main__ import save
from model_screen import DATA, FORM, SCHEMA, STOCK, score, screen_request


def run(approved_cents, output, *, smoke_only):
    count = 1 if smoke_only else len(FORM)
    settings = CarbonSettings(
        gemini_max_requests=count, gemini_budget_cents=approved_cents
    )
    transport = CarbonTransport(settings)
    ceiling = count * transport.cost(
        settings.gemini_max_input_tokens, settings.gemini_max_output_tokens
    )
    if ceiling > approved_cents * 10_000:
        raise ValueError("Approved amount is below the configured evaluation estimate")
    report_dir = (DATA / "reports").resolve()
    output = output.resolve()
    if output.parent != report_dir or output.suffix != ".json":
        raise ValueError(
            "Pick a JSON result under the repository's ignored data/reports directory"
        )
    # Exclusive creation prevents accidentally repeating this paid run for the same result path.
    with output.open("x", encoding="utf-8") as stream:
        stream.write("{}\n")
    result = {
        "requested_model": MODEL,
        "location": settings.google_cloud_location,
        "thinking_level": settings.gemini_thinking_level,
        "max_output_including_thinking": settings.gemini_max_output_tokens,
        "estimated_ceiling_micro_usd": ceiling,
        "rows": [],
    }
    for index in range(count):
        start = perf_counter()
        usage, error = None, None
        if smoke_only:
            block = Block(kind="document_content", text=STOCK[0][1], citations=["S1"])

            class MeasuredCarbonProvider(CarbonProvider):
                def generate(self, context):
                    nonlocal error, usage
                    try:
                        usage = super().generate(context)
                    except CarbonUnavailable as exc:
                        usage, error = exc.usage, str(exc)
                        raise
                    return usage

            blocks, status, _, _ = order_evidence(
                [block],
                MeasuredCarbonProvider(transport),
                Settings(llm_max_calls_per_request=1),
            )
            row = {
                "provider_status": status,
                "error": error,
                "extractive_contract_passed": status == "validated_generation"
                and blocks[0].text == block.text
                and blocks[0].citations == block.citations,
                "duration_ms": round((perf_counter() - start) * 1000, 2),
            }
        else:
            system, context = screen_request(index)
            raw, decoded, finish = "", None, None
            try:
                usage = transport.generate(context, system, SCHEMA)
                raw, finish = usage.output, "STOP"
                decoded = json.loads(raw)
                if not isinstance(decoded, dict):
                    decoded, error = None, "invalid_json_object"
            except CarbonUnavailable as exc:
                usage, error = exc.usage, str(exc)
            except ValueError:
                error = "invalid_json"
            row = score(index, decoded, raw, finish, error, start)
        if usage:
            row["usage"] = {
                key: value for key, value in asdict(usage).items() if key != "output"
            }
        result["rows"].append(row)
        result["reserved_micro_usd"] = transport.reserved_micro_usd
        result["median_duration_ms"] = median(
            item["duration_ms"] for item in result["rows"]
        )
        save(output, result)
        if smoke_only or error in {
            "credentials_unavailable",
            "credentials_invalid",
            "access_denied",
            "model_or_region_unavailable",
            "unexpected_model",
            "budget_exhausted",
            "request_rejected",
            "quota_or_rate_limit",
        }:
            break


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--approved-cents", required=True, type=int)
    parser.add_argument("--smoke-only", action="store_true")
    args = parser.parse_args()
    run(args.approved_cents, args.output, smoke_only=args.smoke_only)

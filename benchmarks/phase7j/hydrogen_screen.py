"""Run a single approved Hydrogen evaluation on the frozen public-evidence fixtures."""

import argparse
import json
import subprocess
from dataclasses import asdict
from hashlib import sha256
from pathlib import Path
from statistics import median, quantiles
from time import perf_counter, sleep

from app.chat.contracts import Block
from app.chat.gemini import (
    MODEL,
    HydrogenProvider,
    HydrogenSettings,
    HydrogenTransport,
    HydrogenUnavailable,
)
from app.chat.generation import order_evidence
from app.core.settings import Settings
from app.ingestion.__main__ import save
from model_screen import DATA, FORM, SCHEMA, STOCK, score, screen_request


def run(
    output,
    *,
    smoke_only,
    confirmed_unbilled_adult_project,
    forms=(),
    resume=False,
    retry_transient=False,
    resume_after_quota_reset=False,
):
    if resume_after_quota_reset and not resume:
        raise ValueError("A quota-reset continuation requires --resume")
    if forms and smoke_only:
        raise ValueError("Choose either a smoke check or frozen screen cases")
    selection = (
        [0]
        if smoke_only
        else [i for i, form in enumerate(FORM) if not forms or form in forms]
    )
    if not selection:
        raise ValueError("No frozen cases selected")
    count = len(selection)
    if not confirmed_unbilled_adult_project:
        raise SystemExit(
            "Confirm adult developer use and billing disabled on the AI Studio project."
        )
    settings = HydrogenSettings(
        _env_file=DATA.parent / ".env",
        gemini_max_requests=count * (2 if retry_transient else 1),
    )
    if not settings.mmcoe_hydrogen_free_tier_api_key:
        raise SystemExit(
            "Set MMCOE_HYDROGEN_FREE_TIER_API_KEY in the ignored .env or environment."
        )
    transport = HydrogenTransport(settings, confirmed_unbilled_adult_project=True)
    report_dir = (DATA / "reports").resolve()
    output = output.resolve()
    if output.parent != report_dir or output.suffix != ".json":
        raise ValueError(
            "Pick a JSON result under the repository's ignored data/reports directory"
        )
    attempt_limit = 2 if retry_transient else 1
    fingerprint = {
        "git_head": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=DATA.parent, text=True
        ).strip(),
        "frozen_sha256": sha256(
            json.dumps(
                [SCHEMA, STOCK, FORM, [screen_request(i) for i in selection]],
                ensure_ascii=False,
            ).encode()
        ).hexdigest(),
        "forms": ["smoke"] if smoke_only else [FORM[i] for i in selection],
        "timeout_seconds": settings.gemini_timeout_seconds,
        "thinking_level": settings.gemini_thinking_level,
        "max_output_including_thinking": settings.gemini_max_output_tokens,
        "max_input_estimate": settings.gemini_max_input_tokens,
        "attempt_limit": attempt_limit,
        "requested_model": MODEL,
    }
    if resume:
        result = json.loads(output.read_text(encoding="utf-8"))
        if result["fingerprint"] != fingerprint:
            raise ValueError("Saved run does not match this checkpoint")
        if result.get("in_flight"):
            raise ValueError(
                "Inspect the unrecorded in-flight request before running more cases"
            )
        stop_reason = result.get("stop_reason")
        if stop_reason:
            if stop_reason != "quota_or_rate_limit" or not resume_after_quota_reset:
                raise ValueError(
                    "Resolve the checkpoint stop condition before resuming"
                )
            result.setdefault("previous_stop_reasons", []).append(
                result.pop("stop_reason")
            )
        transport.requests = result["requests_attempted"]
    else:
        with output.open("x", encoding="utf-8") as stream:
            stream.write("{}\n")
        result = {
            "fingerprint": fingerprint,
            "requested_model": MODEL,
            "api": "Gemini Developer API",
            "billing": "operator-confirmed unbilled project",
            "authorised_spend_usd": 0,
            "planned_cases": count,
            "requests_attempted": 0,
            "rows": [],
        }
        save(output, result)
    transient = {
        "timeout",
        "connection_interrupted",
        "provider_internal",
        "provider_bad_gateway",
        "provider_unavailable",
        "provider_deadline",
    }
    terminal = {
        "credentials_unavailable",
        "credentials_invalid",
        "access_denied",
        "model_or_region_unavailable",
        "unexpected_model",
        "request_limit",
        "request_rejected",
        "quota_or_rate_limit",
    }
    schedule = [
        (index, attempt)
        for index in selection
        for attempt in range(1, attempt_limit + 1)
    ]
    for index, attempt in schedule:
        previous = [row for row in result["rows"] if row["case_index"] == index]
        if attempt <= len(previous) or (
            attempt > 1 and previous[-1]["error"] not in transient
        ):
            continue
        result["in_flight"] = {"case_index": index, "attempt": attempt}
        save(output, result)
        start = perf_counter()
        usage, error, diagnostic = None, None, None
        if smoke_only:
            block = Block(kind="document_content", text=STOCK[0][1], citations=["S1"])

            class MeasuredHydrogenProvider(HydrogenProvider):
                def generate(self, context):
                    nonlocal diagnostic, error, usage
                    try:
                        usage = super().generate(context)
                    except HydrogenUnavailable as exc:
                        usage, error, diagnostic = exc.usage, str(exc), exc
                        raise
                    return usage

            blocks, status, _, _ = order_evidence(
                [block],
                MeasuredHydrogenProvider(transport),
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
            except HydrogenUnavailable as exc:
                usage, error, diagnostic = exc.usage, str(exc), exc
            except ValueError:
                error = "invalid_json"
            row = score(index, decoded, raw, finish, error, start)
        if usage:
            row["usage"] = {
                key: value for key, value in asdict(usage).items() if key != "output"
            }
        row.update(case_index=index, attempt=attempt)
        if diagnostic:
            row.update(
                http_status=diagnostic.http_status, error_type=diagnostic.error_type
            )
        result["rows"].append(row)
        result["in_flight"] = None
        result["requests_attempted"] = transport.requests
        if error in terminal:
            result["stop_reason"] = error
        durations = [item["duration_ms"] for item in result["rows"]]
        result["median_duration_ms"] = median(durations)
        result["p95_duration_ms"] = (
            quantiles(durations, n=20, method="inclusive")[-1]
            if len(durations) > 1
            else durations[0]
        )
        save(output, result)
        print(row.get("form", "smoke"), attempt, error or "response", flush=True)
        if smoke_only or error in terminal:
            break
        if (index, attempt) != schedule[-1]:
            sleep(
                max(0, 16 - (perf_counter() - start)),
            )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--confirm-unbilled-adult-project", action="store_true")
    parser.add_argument("--smoke-only", action="store_true")
    parser.add_argument("--form", choices=FORM, action="append", default=[])
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--resume-after-quota-reset", action="store_true")
    parser.add_argument("--retry-transient", action="store_true")
    args = parser.parse_args()
    run(
        args.output,
        smoke_only=args.smoke_only,
        forms=args.form,
        resume=args.resume,
        retry_transient=args.retry_transient,
        resume_after_quota_reset=args.resume_after_quota_reset,
        confirmed_unbilled_adult_project=args.confirm_unbilled_adult_project,
    )

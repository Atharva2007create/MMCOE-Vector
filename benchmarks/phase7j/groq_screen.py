"""Run the frozen public-evidence screen on a confirmed Groq Free Plan."""

import argparse
import json
import os
from hashlib import sha256
from pathlib import Path
from time import perf_counter, sleep

import httpx
from app.ingestion.__main__ import save
from dotenv import dotenv_values
from model_screen import DATA, FORM, SCHEMA, score, screen_request

MODEL = "openai/gpt-oss-120b"
ENDPOINT = "https://api.groq.com/openai/v1/chat/completions"
TOKEN_CAP = 1024
TIMEOUT_SECONDS = 36


def run(output, *, confirmed_free_plan, resume, resume_after_quota_reset=False):
    if resume_after_quota_reset and not resume:
        raise ValueError("A quota reset continuation requires --resume")
    if not confirmed_free_plan:
        raise ValueError("Confirm a Groq Free Plan without billing")
    output = output.resolve()
    if output.parent != (DATA / "reports").resolve() or output.suffix != ".json":
        raise ValueError("Use an ignored data/reports JSON output")
    key = os.environ.get("GROQ_API_KEY") or dotenv_values(DATA.parent / ".env").get(
        "GROQ_API_KEY"
    )
    if not key:
        raise ValueError("Set GROQ_API_KEY in the ignored .env or process environment")
    requests = [screen_request(index) for index in range(len(FORM))]
    fingerprint = sha256(
        json.dumps([MODEL, SCHEMA, requests, TOKEN_CAP, TIMEOUT_SECONDS]).encode()
    ).hexdigest()
    if resume:
        result = json.loads(output.read_bytes())
        if result["fingerprint"] != fingerprint or result.get("in_flight") is not None:
            raise ValueError("Resolve the checkpoint stop condition before resuming")
        stop = result.get("stop_reason")
        if stop:
            if stop != "http_429" or not resume_after_quota_reset:
                raise ValueError(
                    "Resolve the checkpoint stop condition before resuming"
                )
            result.setdefault("prior_stop_reasons", []).append(
                result.pop("stop_reason")
            )
            save(output, result)
    else:
        with output.open("x", encoding="utf-8") as stream:
            stream.write("{}\n")
        result = {
            "fingerprint": fingerprint,
            "model": MODEL,
            "plan": "operator-confirmed Free Plan",
            "spend_usd": 0,
            "rows": [],
        }
    with httpx.Client(
        timeout=TIMEOUT_SECONDS,
        trust_env=False,
        follow_redirects=False,
        headers={"Authorization": f"Bearer {key}"},
    ) as client:
        for index in range(len(result["rows"]), len(FORM)):
            system, context = requests[index]
            result["in_flight"] = FORM[index]
            save(output, result)
            started = perf_counter()
            raw, value, finish, failure, status, usage = (
                "",
                None,
                None,
                None,
                None,
                None,
            )
            try:
                response = client.post(
                    ENDPOINT,
                    json={
                        "model": MODEL,
                        "messages": [
                            {"role": "system", "content": system},
                            {"role": "user", "content": context},
                        ],
                        "max_completion_tokens": TOKEN_CAP,
                        "reasoning_effort": "low",
                        "response_format": {
                            "type": "json_schema",
                            "json_schema": {
                                "name": "grounded_claim",
                                "strict": True,
                                "schema": SCHEMA,
                            },
                        },
                    },
                )
                status = response.status_code
                response.raise_for_status()
                body = response.json()
                if body.get("model") != MODEL:
                    failure = "unexpected_model"
                else:
                    usage = body.get("usage")
                    choice = body["choices"][0]
                    raw = choice["message"]["content"] or ""
                    finish = choice.get("finish_reason")
                    value = json.loads(raw)
                    if not isinstance(value, dict):
                        value = None
                        failure = "invalid_json_object"
            except httpx.HTTPStatusError:
                failure = f"http_{status}"
            except httpx.TimeoutException:
                failure = "timeout"
            except httpx.HTTPError:
                failure = "transport_error"
            except (KeyError, IndexError, TypeError, ValueError):
                failure = "invalid_output"
            row = score(index, value, raw, finish, failure, started)
            row.update(http_status=status, usage=usage)
            result["rows"].append(row)
            result["in_flight"] = None
            if (
                status in {400, 401, 402, 403, 404, 429}
                or failure == "unexpected_model"
            ):
                result["stop_reason"] = failure
            save(output, result)
            print(FORM[index], failure or "response", flush=True)
            if result.get("stop_reason"):
                break
            if index + 1 < len(FORM):
                sleep(max(0, 8 - (perf_counter() - started)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--confirm-free-plan", action="store_true")
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--resume-after-quota-reset", action="store_true")
    args = parser.parse_args()
    run(
        args.output,
        confirmed_free_plan=args.confirm_free_plan,
        resume=args.resume,
        resume_after_quota_reset=args.resume_after_quota_reset,
    )

"""Opt-in hosted reference for the fixed public-evidence screening dataset."""

import argparse
import json
import os
from decimal import Decimal
from pathlib import Path
from time import perf_counter

import httpx
from app.ingestion.__main__ import save
from model_screen import FORM, LANG, LANGUAGES, SCHEMA, STOCK

MODEL = "gpt-6.1-terra"
ENDPOINT = "https://api.openai.com/v1/chat/completions"
OUTPUT_LIMIT = 160
MAX_INPUT_DOLLARS_PER_MILLION = Decimal("10")
MAX_OUTPUT_DOLLARS_PER_MILLION = Decimal("50")


def public_cases():
    for index, form in enumerate(FORM):
        family, evidence, _, questions = STOCK[index % len(STOCK)]
        language = LANGUAGES[LANG[index]]
        script = "Latin" if form.startswith("roman") or language == "English" else "Devanagari"
        yield (
            family,
            form,
            {
                "model": MODEL,
                "store": False,
                "max_completion_tokens": OUTPUT_LIMIT,
                "response_format": {
                    "type": "json_schema",
                    "json_schema": {"name": "grounded_claim", "strict": True, "schema": SCHEMA},
                },
                "messages": [
                    {
                        "role": "system",
                        "content": f"Answer in {language} using {script} script from the public evidence only. Use one short sentence. Separate the evidence identifier from the answer text.",
                    },
                    {
                        "role": "user",
                        "content": json.dumps(
                            {
                                "question": questions[index],
                                "evidence": [{"id": "E1", "text": evidence}],
                            },
                            ensure_ascii=False,
                        ),
                    },
                ],
            },
        )


def upper_bound(payload):
    # Count encoded bytes, add protocol headroom and apply deliberately rounded-up rates.
    input_ceiling = len(json.dumps(payload, ensure_ascii=False).encode()) + 2048
    return (
        input_ceiling * MAX_INPUT_DOLLARS_PER_MILLION
        + OUTPUT_LIMIT * MAX_OUTPUT_DOLLARS_PER_MILLION
    ) / 1_000_000


def run(output, approved_cap):
    cases = list(public_cases())
    ceiling = sum(upper_bound(payload) for _, _, payload in cases)
    if not (ceiling <= approved_cap <= Decimal("1.00")):
        raise ValueError("The approved ceiling does not permit the fixed seven requests")
    if output.exists():
        raise ValueError("A reference trace already exists; review it before issuing more requests")
    key = os.environ.get("OPENAI_API_KEY")
    if not key:
        raise RuntimeError("The approved provider credential is missing")
    result = {
        "model": MODEL,
        "synthetic_public_only": True,
        "estimated_upper_usd": str(ceiling),
        "rows": [],
    }
    with httpx.Client(
        timeout=35,
        trust_env=False,
        follow_redirects=False,
        headers={"Authorization": f"Bearer {key}"},
    ) as client:
        for family, form, payload in cases:
            start = perf_counter()
            row = {"family": family, "form": form, "independent_review": "pending"}
            try:
                response = client.post(ENDPOINT, json=payload)
                response.raise_for_status()
                output_body = response.json()
                row["response"] = output_body["choices"][0]["message"].get("content")
                row["usage"] = output_body.get("usage")
            except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError) as exc:
                row["error"] = type(exc).__name__
            row["duration_ms"] = round((perf_counter() - start) * 1000, 2)
            result["rows"].append(row)
            save(output, result)
            if "error" in row:
                break


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--explicitly-approved-usd", required=True, type=Decimal)
    arguments = parser.parse_args()
    run(arguments.output, arguments.explicitly_approved_usd)

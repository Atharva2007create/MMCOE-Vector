"""Retest the retained llama.cpp models with backend-owned citation identifiers."""

import json
import re
import subprocess
import sys
from hashlib import file_digest
from pathlib import Path
from time import monotonic, perf_counter, sleep

import httpx
from app.ingestion.__main__ import save

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "phase7i"))
from gold_generation import (
    BASELINE,
    DATA,
    DIGITS,
    FORM,
    LANG,
    STOCK,
    STRONG,
    available_memory,
)

SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["text", "evidence_id"],
    "properties": {
        "text": {"type": "string"},
        "evidence_id": {"type": "string", "enum": ["E1"]},
    },
}
LANGUAGES = {"en": "English", "hi": "Hindi", "mr": "Marathi"}
CONFIG = {
    "ctx_size": 1024,
    "threads": 3,
    "max_tokens": 88,
    "timeout_seconds": 36,
    "thinking": False,
}


def screen_request(index):
    _, evidence, _, questions = STOCK[index % len(STOCK)]
    lang = LANG[index]
    script = screen_script(index)
    return (
        f"Answer in {LANGUAGES[lang]} using {script} script. Use only the supplied public fact. Write one short sentence. Put the supplied evidence ID in evidence_id. Do not add a citation or URL to the text. Preserve the question's scope and exact values.",
        json.dumps(
            {
                "question": questions[index],
                "evidence": [{"id": "E1", "text": evidence}],
            },
            ensure_ascii=False,
        ),
    )


def screen_script(index):
    return (
        "Latin"
        if FORM[index].startswith("roman") or LANG[index] == "en"
        else "Devanagari"
    )


def screen(client, index):
    system, content = screen_request(index)
    start = perf_counter()
    decoded, raw, error = None, "", None
    try:
        response = client.post(
            "http://127.0.0.1:8092/v1/chat/completions",
            json={
                "model": "phase7j-screen",
                "temperature": 0,
                "max_tokens": CONFIG["max_tokens"],
                "chat_template_kwargs": {"enable_thinking": False},
                "response_format": {
                    "type": "json_schema",
                    "json_schema": {
                        "name": "grounded_claim",
                        "strict": True,
                        "schema": SCHEMA,
                    },
                },
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": content},
                ],
            },
        )
        response.raise_for_status()
        candidate = response.json()["choices"][0]
        raw = candidate["message"]["content"] or ""
        decoded = json.loads(raw)
        if not isinstance(decoded, dict):
            raise TypeError("Expected object")
        finish = candidate.get("finish_reason")
    except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError) as exc:
        finish = None
        error = type(exc).__name__
    return score(index, decoded, raw, finish, error, start)


def score(index, decoded, raw, finish, error, start):
    family, _, expected, _ = STOCK[index % len(STOCK)]
    form, script = FORM[index], screen_script(index)
    section = (decoded or {}).get("text") if isinstance(decoded, dict) else None
    schema = (
        isinstance(section, str)
        and bool(section.strip())
        and set(decoded) == {"text", "evidence_id"}
    )
    claim = section if isinstance(section, str) else raw
    normal = re.sub(r"(?<=\d)[, ](?=\d)", "", claim.casefold().translate(DIGITS))
    marker_match = all(re.search(marker, normal) for marker in expected)
    script_ok = bool(claim) and bool(re.search(r"[\u0900-\u097f]", claim)) == (
        script == "Devanagari"
    )
    evidence_id_correct = bool(
        schema and decoded.get("evidence_id") == "E1" and "://" not in claim
    )
    return {
        "family": family,
        "form": form,
        "factual_markers": marker_match,
        "schema": schema,
        "evidence_id_correct": evidence_id_correct,
        "script_matches": script_ok,
        "strict_automated_screen": marker_match
        and schema
        and evidence_id_correct
        and script_ok,
        "manual_language_and_entailment": "pending",
        "finish_reason": finish,
        "error": error,
        "duration_ms": round((perf_counter() - start) * 1000, 2),
        "response": raw,
    }


def run(model, output):
    name, expected_hash = BASELINE if model == "baseline" else STRONG
    folder = "phase3-generation" if model == "baseline" else "phase7i-qwen4"
    weights = DATA / "processed" / folder / name
    with weights.open("rb") as stream:
        if file_digest(stream, "sha256").hexdigest() != expected_hash:
            raise ValueError("Retained model checksum failed")
    binary = DATA / "processed/phase3-generation/llama-b13093/llama-server.exe"
    opening = available_memory()
    if not opening or opening < (2_150_000_000 if model == "4b" else 1_150_000_000):
        save(
            output,
            {
                "model": model,
                "sha256": expected_hash,
                "blocked": "insufficient opening memory",
                "opening_available_bytes": opening,
                "rows": [],
            },
        )
        return
    with output.with_suffix(".runtime.log").open("ab") as log:
        proc = subprocess.Popen(
            [
                str(binary),
                "--model",
                str(weights),
                "--alias",
                "phase7j-screen",
                "--host",
                "127.0.0.1",
                "--port",
                "8092",
                "--n-gpu-layers",
                "0",
                "--parallel",
                "1",
                "--ctx-size",
                str(CONFIG["ctx_size"]),
                "--threads",
                str(CONFIG["threads"]),
                "--no-webui",
            ],
            stdout=log,
            stderr=subprocess.STDOUT,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        try:
            with httpx.Client(
                trust_env=False, timeout=CONFIG["timeout_seconds"]
            ) as client:
                deadline = monotonic() + 90
                while monotonic() < deadline and proc.poll() is None:
                    try:
                        if (
                            client.get(
                                "http://127.0.0.1:8092/health", timeout=2
                            ).status_code
                            == 200
                        ):
                            break
                    except httpx.HTTPError:
                        pass
                    sleep(1)
                else:
                    raise RuntimeError("Loopback model did not become ready")
                report = {
                    "model": model,
                    "sha256": expected_hash,
                    "config": CONFIG,
                    "opening_available_bytes": opening,
                    "min_observed_available_bytes": opening,
                    "rows": [],
                }
                for index in range(len(FORM)):
                    result = screen(client, index)
                    report["rows"].append(result)
                    free = available_memory()
                    if free:
                        report["min_observed_available_bytes"] = min(
                            report["min_observed_available_bytes"], free
                        )
                    save(output, report)
                    print(
                        model,
                        index + 1,
                        result["strict_automated_screen"],
                        result["error"],
                        result["duration_ms"],
                        flush=True,
                    )
        finally:
            if proc.poll() is None:
                proc.terminate()
                proc.wait(timeout=15)


if __name__ == "__main__":
    run(sys.argv[1], Path(sys.argv[2]))

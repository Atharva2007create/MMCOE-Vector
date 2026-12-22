"""One-shot, private Free Plan selection trial. No grading labels in provider requests."""

import argparse
import json
import sys
from datetime import UTC, datetime
from time import perf_counter, sleep

import httpx
from app.chat.groq import (
    ENDPOINT,
    MIN_START_INTERVAL,
    MODEL,
    TIMEOUT_SECONDS,
    TOKEN_CAP,
    GroqSettings,
    quota_headers,
)
from app.ingestion.__main__ import DATA
from app.knowledge.disclosure import restricted_passage
from app.knowledge.documentary_query import interpret_documentary_query
from pilot import CHECKPOINTS, HERE, connect
from scorecard import load
from selector_inputs import (
    FIELDS,
    INPUT,
    PROMPT_LIMIT,
    STATUSES,
    allowed,
    archive_spans,
    body_for,
    check_state,
    clean,
    diagnostic,
    digest,
    order,
    pack_hash,
)

REVIEWED = "0599557980bbd2cac712f866c98e94f683bd1586673b085253874340c7c8bd67"
LEDGER = CHECKPOINTS / "selector-diagnostic.jsonl"


def validate(value, items):
    if (
        not isinstance(value, dict)
        or set(value) != set(FIELDS) | {"status"}
        or value["status"] not in STATUSES
    ):
        raise ValueError("Schema")
    for field in FIELDS:
        ids = value[field]
        if (
            not isinstance(ids, list)
            or not all(isinstance(k, str) and k in items for k in ids)
            or len(ids) != len(set(ids))
        ):
            raise ValueError("Unknown or repeated anchor")
    ranked = value["ranked"]
    primary = value["primary"]
    blocked = set(value["inapplicable"] + value["conflicts"])
    if (
        len(ranked) > 5
        or ranked[: len(primary)] != primary
        or set(primary) & set(value["conditions"])
        or blocked.intersection(primary + value["conditions"])
        or (value["status"] == "insufficient") != (not primary)
        or value["status"] == "insufficient"
        and value["conditions"]
    ):
        raise ValueError("Inconsistent selection")
    return value


def approval(entries, indices):
    hashes = {str(i): pack_hash(entries[str(i)]["body"]) for i in indices}
    return digest(json.dumps(hashes, sort_keys=True).encode())


def verify(entries, indices, expected):
    state, _ = check_state()
    qs = load(HERE / "selector-queries.json")
    cases = load(HERE / "pilot-fixture.json")["cases"]
    if (
        len(indices) > 21
        or len(indices) != len(set(indices))
        or approval(entries, indices) != expected
    ):
        raise ValueError("No approval for these exact requests")
    engine = connect()
    try:
        lookup = archive_spans(engine, state["identity"])
    finally:
        engine.dispose()
    for i in indices:
        case = cases[i]
        name = case["id"]
        entry = entries[str(i)]
        if state["pools"][name]["exact_rows"] or entry["reserved_input"] > PROMPT_LIMIT:
            raise ValueError("Not a permitted documentary call")
        keys = set(order(state, name))
        for code, item in entry["items"].items():
            p = lookup[item["key"]]
            source = p.source
            heading = " / ".join(
                dict.fromkeys(
                    filter(
                        None,
                        (
                            source.source,
                            source.academic_year,
                            clean(source.title),
                            clean(source.section),
                        ),
                    )
                )
            )
            anchor = item["anchor"]
            if (
                p.key not in keys
                or not anchor
                or anchor not in clean(p.quote)
                or code != "P" + digest((p.key + anchor).encode())[:5]
                or item["heading"] != heading
                or not allowed(heading, anchor)
                or restricted_passage(anchor, source.url)
                or restricted_passage(heading, source.url)
                or restricted_passage(p.quote, source.url)
            ):
                raise ValueError("Unapproved evidence")
        query = case["query"]
        recreated = body_for(
            query,
            qs["english"].get(str(i), ""),
            entry["items"],
            interpret_documentary_query(query),
        )
        if entry["sha256"] != pack_hash(recreated) or entry["sha256"] != pack_hash(entry["body"]):
            raise ValueError("Payload changed")


def provider_call(client, entry):
    row = {}
    start = perf_counter()
    try:
        response = client.post(ENDPOINT, json=entry["body"])
        row.update(http_status=response.status_code, limits=quota_headers(response))
        response.raise_for_status()
        data = response.json()
        if data["model"] != MODEL or len(data["choices"]) != 1:
            raise ValueError("Unexpected provider")
        usage = data["usage"]
        row["usage"] = {k: usage[k] for k in ("prompt_tokens", "completion_tokens", "total_tokens")}
        row["usage"]["reasoning_tokens"] = usage.get("completion_tokens_details", {}).get(
            "reasoning_tokens"
        )
        if (
            any(
                type(usage[k]) is not int or usage[k] < 0
                for k in ("prompt_tokens", "completion_tokens", "total_tokens")
            )
            or usage["prompt_tokens"] > PROMPT_LIMIT
            or usage["completion_tokens"] > TOKEN_CAP
            or usage["total_tokens"] != usage["prompt_tokens"] + usage["completion_tokens"]
        ):
            raise ValueError("Token budget")
        choice = data["choices"][0]
        row["finish"] = choice["finish_reason"]
        if row["finish"] != "stop":
            raise ValueError("Incomplete selection")
        try:
            row["selection"] = validate(json.loads(choice["message"]["content"]), entry["items"])
        except (TypeError, ValueError):
            row["invalid_selection"] = True
        limits = row["limits"]
        if (
            int(limits["x-ratelimit-limit-requests"]) != 100
            or int(limits["x-ratelimit-limit-tokens"]) != 8000
            or int(limits["x-ratelimit-remaining-requests"]) <= 12
            or int(limits["x-ratelimit-remaining-tokens"]) < PROMPT_LIMIT + TOKEN_CAP
        ):
            row["stop"] = "quota_or_plan_boundary"
    except (httpx.HTTPError, KeyError, TypeError, IndexError, ValueError) as err:
        row["stop"] = type(err).__name__
    row["model_ms"] = round((perf_counter() - start) * 1000, 2)
    return row


def run(confirmed, reviewed):
    if not confirmed or reviewed != REVIEWED:
        raise ValueError("Requires confirmed unbilled private use and exact approved payloads")
    sys.path.insert(0, str(HERE.parent / "phase7j"))
    from groq_application import require_passing_qualification

    require_passing_qualification(DATA / "reports/phase7stage1b-qualification-grade.json")
    key = GroqSettings(_env_file=DATA.parent / ".env").groq_api_key
    if not key or not key.get_secret_value().strip():
        raise ValueError("Missing credential")
    data = load(INPUT)
    entries = data["entries"]
    indices = diagnostic(
        load(HERE / "pilot-fixture.json")["cases"],
        check_state()[1],
        load(HERE / "selector-queries.json")["controls"],
    )
    if LEDGER.exists():
        raise ValueError("Existing ledger. Inspect checkpoint before any further execution.")
    verify(entries, indices, reviewed)
    with (
        LEDGER.open("x", encoding="utf-8") as log,
        httpx.Client(
            timeout=TIMEOUT_SECONDS,
            trust_env=False,
            follow_redirects=False,
            headers={"Authorization": f"Bearer {key.get_secret_value()}"},
        ) as client,
    ):
        for i in indices:
            entry = entries[str(i)]
            marker = {
                "index": i,
                "sha256": entry["sha256"],
                "utc": datetime.now(UTC).isoformat(),
            }
            log.write(
                json.dumps({**marker, "state": "started", "reserved": PROMPT_LIMIT + TOKEN_CAP})
                + "\n"
            )
            log.flush()
            start = perf_counter()
            row = provider_call(client, entry)
            log.write(json.dumps({**marker, "state": "finished", **row}) + "\n")
            log.flush()
            print(i, row, flush=True)
            if row.get("stop"):
                break
            if i != indices[-1]:
                sleep(max(0, MIN_START_INTERVAL - (perf_counter() - start)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--private-free-plan", action="store_true")
    parser.add_argument("--approved", required=True)
    args = parser.parse_args()
    run(args.private_free_plan, args.approved)

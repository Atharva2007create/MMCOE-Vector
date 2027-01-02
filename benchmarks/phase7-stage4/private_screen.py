"""Private, hash-pinned synthetic evaluation. No chat inputs or database writes."""

import json
import sys
import time
from hashlib import sha256

from app.chat.contracts import GeneratedSummary
from app.chat.generation import ProviderUnavailable
from app.chat.groq import PRIVATE_START_INTERVAL, GroqProvider, GroqSettings
from archive_registry import fixture, official_url
from navigator import safe
from replay import HERE, key, rc
from sqlalchemy import text

sys.path.insert(0, str(HERE.parent / "phase7j"))
from groq_application import require_passing_qualification

DATA = HERE.parents[1] / "data"


def digest(s):
    return sha256(s.encode()).hexdigest()


def panel():
    return json.loads((HERE / "admissions-v1.json").read_bytes())


def facts(conn):
    rows = conn.execute(
        text("""select f.id,f.programme,f.branch,f.amount,f.route,f.details,v.id as edition,v.academic_year,e.page,e.table_no,e.row_no,r.url from kb_fact f join kb_evidence e on f.evidence_id=e.id join kb_version v on e.version_id=v.id join kb_resource r on v.resource_id=r.id
    where v.active and e.active and f.active and v.review_status='VERIFIED' and f.status='VERIFIED' and f.kind='vacancy' and f.unit='SEATS' and f.round='1' and f.academic_year=v.academic_year and v.academic_year='2026-27' and r.source_id='MMCOE' and v.final_url=r.url and f.route in ('DSE ACAP','M.Tech ACAP') order by f.programme,f.branch limit 30""")
    ).all()
    return [
        r
        for r in rows
        if official_url(r.url, "MMCOE")
        and r.page
        and r.table_no
        and r.row_no
        and r.amount is not None
        and r.amount == int(r.amount)
        and r.amount >= 0
        and safe(r.branch, r.url)
    ]


def record_text(r):
    return f"{r.academic_year} {r.route} R1, {r.branch}: {int(r.amount)} seat{'s' if r.amount != 1 else ''} ({r.details['notice_date']})."


def payload(q, items):
    return json.dumps(
        {
            "question": q,
            "response_language": "en",
            "evidence": [
                {"id": "E" + str(i + 1), "text": v} for i, v in enumerate(items)
            ],
        },
        ensure_ascii=False,
        separators=(",", ":"),
    )


def candidates(conn):
    bank = facts(conn)
    for i, case in enumerate(panel()):
        if len(case) != 4:
            continue
        q = case[0]
        # Retrieve by user terms, never by target labels.
        pool = [
            r
            for r in bank
            if r.programme.casefold() in q.casefold()
            and r.academic_year in q
            and r.route.lower() in q.lower()
        ]
        pool.sort(key=lambda r: key(q + r.id))
        if len(pool) > 3:
            pool.sort(key=lambda r: r.branch.casefold() not in q.casefold())
            pool = sorted(pool[:3], key=lambda r: key(r.id + q))
        assert 2 <= len(pool) <= 4
        yield f"A{i + 1}", payload(q, [record_text(r) for r in pool]), pool
    titles = conn.execute(
        text(
            """select v.id,v.title,v.academic_year,r.source_id,r.url from kb_version v join kb_resource r on r.id=v.resource_id where v.active and r.url=v.final_url and r.source_id in ('MMCOE','MAHA_CET') and (v.title ilike '%brochure%' or v.title ilike '%curriculum%' or v.title ilike '%FAQ%') limit 65"""
        )
    ).all()
    from candidate import tokens

    for case in fixture():
        if case["id"] not in {
            "grounding-03",
            "grounding-12",
            "grounding-56",
            "grounding-67",
        }:
            continue
        q = case["query"]
        pool = [
            r
            for r in titles
            if safe(r.title, r.url)
            and official_url(r.url, r.source_id)
            and not any(
                w in r.title.lower()
                for w in ["nursing", "bhmct", "mca", "mba", "hmct", "p-o-aslp"]
            )
        ]
        pool.sort(key=lambda r: (-len(tokens(q) & tokens(r.title)), r.id))
        pool = sorted(pool[:3], key=lambda r: key(r.id + q))
        yield case["id"], payload(q, [r.title for r in pool]), pool


def select(result, context):
    try:
        claims = GeneratedSummary.model_validate_json(result.output).claims
    except ValueError:
        return None
    if len(claims) != 1:
        return None
    claim = claims[0]
    items = json.loads(context)["evidence"]
    return next(
        (
            i
            for i, item in enumerate(items)
            if claim.evidence_id == item["id"] and claim.text == item["text"]
        ),
        None,
    )


def run(live, host=False):
    require_passing_qualification(
        DATA / "reports/phase7stage1b-qualification-grade.json"
    )
    db = rc.connect()
    with db.connect() as c:
        packets = list(candidates(c))
    db.dispose()
    hashes = {k: digest(s) for k, s, _ in packets}
    if not live:
        for k, s, _ in packets:
            print(k, s)
        print(hashes)
        return
    pinned = json.loads((HERE / "groq-approved.json").read_bytes())
    if pinned != hashes or len(packets) > 12:
        raise ValueError("unapproved context")
    if host:
        original = (HERE / "groq-private.jsonl").read_text().splitlines()
        if (
            len(original) != 1
            or json.loads(original[0]).get("error") != "groq_http_403"
        ):
            raise ValueError("Host check only after network denial")
    provider = GroqProvider(
        GroqSettings(
            _env_file=DATA.parent / ".env",
            groq_private_max_requests=len(packets),
            groq_private_token_budget=3000 * len(packets),
        ),
        DATA
        / "reports"
        / (
            "stage4-guide-groq-host.requests.jsonl"
            if host
            else "stage4-guide-groq.requests.jsonl"
        ),
        frozenset(hashes.values()),
        confirmed_private_unbilled=True,
    )
    with (HERE / ("groq-host.jsonl" if host else "groq-private.jsonl")).open(
        "x"
    ) as out:
        for k, context, pool in packets:
            time.sleep(
                max(
                    0,
                    provider.last_start
                    + PRIVATE_START_INTERVAL
                    + 0.1
                    - time.monotonic(),
                )
            )
            t = time.monotonic()
            try:
                result = provider.generate(context)
            except ProviderUnavailable as error:
                print(k, str(error), flush=True)
                print(
                    json.dumps({"case": k, "error": str(error)}), file=out, flush=True
                )
                break
            idx = select(result, context)
            row = {
                "case": k,
                "digest": hashes[k],
                "selected": key(pool[idx].id) if idx is not None else None,
                "tokens": result.tokens,
                "latency_ms": round((time.monotonic() - t) * 1000, 1),
            }
            print(row, flush=True)
            print(json.dumps(row), file=out, flush=True)


if __name__ == "__main__":
    run(
        sys.argv[1:] in (["--confirmed-unbilled"], ["--host-confirmed-unbilled"]),
        sys.argv[1:] == ["--host-confirmed-unbilled"],
    )

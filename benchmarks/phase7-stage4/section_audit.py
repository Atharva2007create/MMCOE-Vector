"""Post-run evaluation only. Keep questions, source text and reviewer material local."""

import csv
import json
from secrets import SystemRandom
from unittest.mock import patch
from uuid import uuid4

from app.chat import service
from app.chat.query import Context
from archive_registry import fixture
from candidate import refined_form
from cited4 import Section
from compare import read
from location_check import connected
from locator import official_url
from memory_check import check_state
from navigator import safe, supported
from replay import HERE, Capture, key, rc
from review_votes import FIELDS
from task_review import review_key


def verify_block(block, cite, items):
    body = block.get("original_text") or block["text"]
    _, mark, quote = body.partition("Official source excerpt: “")
    for r in items:
        if r.id != cite["evidence_id"]:
            continue
        for c in r.citations:
            if (
                (c.url, c.title, c.page, c.section)
                != (cite["url"], cite["title"], cite["page"], cite["section"])
                or not c.active
                or not official_url(c.url, c.source)
                or c.resolved_url not in (None, "", c.url)
            ):
                continue
            if mark and quote.endswith("”") and supported(r, quote[:-1]):
                return "span"
            if not mark and c.title in body and safe(c.title, c.url):
                return "title"
    raise ValueError("Unbound block")


def trace(q, app, tr, db, ref):
    i = q["id"]
    tr.calls.clear()
    tr.items = []
    tr.elapsed = 0
    result = rc.evaluate_case(
        {
            **q,
            "expect": {k: v for k, v in q["expect"].items() if k != "retrieval_topic"},
        },
        app,
        db,
    )
    a = app.last_answer
    result.update(answer=a, effective_context=app.last_context)
    assert rc.score(q, result, db)["checks"] == ref["checks"], i
    assert [
        [key(b.get("original_text") or b["text"]), b["citations"]] for b in a["blocks"]
    ] == ref["claims"], i
    refs = {c["id"]: c for c in a["citations"]}
    support = []
    for b in a["blocks"]:
        assert b["citations"]
        for label in b["citations"]:
            ct = refs[label]
            proof = verify_block(b, ct, tr.items)
            support.append([label, key(ct["evidence_id"]), proof])
    pool = ref["audit"].get("bounded", {})
    v = q["expect"]["evidence"][0]["version_id"]
    target = rc.fold(q["expect"]["claim"])
    hits = {
        key(r.id)
        for r in tr.items
        if r.content
        and rc.fold(r.content).find(target) >= 0
        and any(c.version == v and safe(r.content, c.url) for c in r.citations)
    }
    ranks = {
        k: next((n for n, h in enumerate(ids, 1) if h in hits), None)
        for k, ids in pool.items()
    }
    return {
        "review_key": review_key(q["query"], a),
        "semantic": "pending",
        "support": support,
        "ranks": ranks,
        "pools": {k: len(ids) for k, ids in pool.items()},
        "source_trace": ref["audit"].get("spans", []),
    }


def paired():
    prior = {x["id"]: x for x in read("reader")}
    out = {}
    for label in ("scope4", "links4", "cited4", "section4"):
        current = {x["id"]: x for x in read(label)}
        assert len(current) == 280 and current.keys() == prior.keys()
        assert all(
            all(prior[i][k] == r[k] for k in ("question", "expected"))
            for i, r in current.items()
        )

        def metric(r, m):
            return r["passed"] if m == "grounding" else r["checks"][m]

        out[label] = {}
        for m in ("grounding", "supporting_source", "status", "claim"):
            opened = {
                i
                for i, r in prior.items()
                if i.startswith("grounding-") and metric(r, m)
            }
            closed = {
                i
                for i, r in current.items()
                if i.startswith("grounding-") and metric(r, m)
            }
            out[label][m] = {
                "pass": len(closed),
                "gain": sorted(closed - opened),
                "loss": sorted(opened - closed),
            }
        out[label]["other_changes"] = [
            i
            for i in prior
            if not i.startswith("grounding-")
            and prior[i]["checks"] != current[i]["checks"]
        ]
    return out, current


def main():
    variants, ref = paired()
    dest = HERE.parents[1] / "data/reports/section4-forms"
    original = json.loads((HERE / "reader-deltas.json").read_bytes())["opening_misses"]
    origin = json.loads((HERE / "reader-origin.json").read_bytes())["cases"]
    db = rc.connect()
    answers = {}
    stats = {}
    states = {}
    try:
        tr = Capture(db)
        app = Section(tr, rc.Settings())
        with patch.object(service, "detect", refined_form):
            for q in fixture():
                i = q["id"]
                if q["component"] == "parameters":
                    tr.calls.clear()
                    tr.items = []
                    tr.elapsed = 0
                    _, ctx = app.answer(
                        q["query"], Context(), uuid4(), response_language="auto"
                    )
                    states[i] = check_state(q, ctx)
                    continue
                if q["component"] != "grounding":
                    continue
                row = ref[i]
                try:
                    check = trace(q, app, tr, db, row)
                except Exception as exc:
                    raise RuntimeError(i) from exc
                check["equivalent"] = connected(row, origin[i])
                if i in original and original[i]["result"] != "recovered":
                    check["opening_cause"] = original[i]["result"]
                    check["version"] = original[i]["expected"]
                    check["review"] = original[i]["review"]
                    check["remaining"] = row["failed"]
                stats[i] = check
                a = app.last_answer
                answers[check["review_key"]] = {
                    "question": q["query"],
                    "answer": a["answer"],
                    "links": [
                        {k: c.get(k) for k in ("id", "title", "url", "page", "section")}
                        for c in a["citations"]
                    ],
                }
    finally:
        db.dispose()
    assert len(stats) == len(states) == 70
    print(
        len(answers),
        sum(x["equivalent"] for x in stats.values()),
        sum(all(x.values()) for x in states.values()),
    )
    print([(k, x["ranks"], x["pools"]) for k, x in stats.items() if x["ranks"]])
    dest.mkdir(exist_ok=True)
    for suffix in ("A", "B"):
        keys = list(answers)
        SystemRandom().shuffle(keys)
        with (dest / f"blind-{suffix}.csv").open(
            "x", encoding="utf-8-sig", newline=""
        ) as f:
            writer = csv.writer(f)
            writer.writerow(["review_key", *FIELDS, "reason"])
            writer.writerows([k] + [""] * 7 for k in keys)
        with (dest / f"packet-{suffix}.jsonl").open("x", encoding="utf8") as f:
            for k in keys:
                print(
                    json.dumps({"review_key": k, **answers[k]}, ensure_ascii=False),
                    file=f,
                )
    with (HERE / "section4-revised.json").open("x") as f:
        json.dump({"cases": stats, "variants": variants, "states": states}, f, indent=2)


if __name__ == "__main__":
    main()

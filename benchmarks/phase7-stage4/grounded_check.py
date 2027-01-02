"""Re-run only the frozen grounding panel. Never feed a reference label to navigation."""

import json
from secrets import SystemRandom
from unittest.mock import patch

from app.chat import service
from archive_registry import fixture
from candidate import refined_form
from compare import read
from grounded import Grounded, same_locator
from locator import official_url
from navigator import safe, supported
from replay import HERE, Capture, key, rc
from task_review import review_key


def attest(b, refs, items):
    msg = b.get("original_text") or b["text"]
    _, mark, quote = msg.partition("Official source excerpt: “")
    selected = []
    for label in b["citations"]:
        ct = refs[label]
        found = []
        for row in items:
            for c in row.citations:
                if (row.id, c.url, c.title, c.page, c.section) != (
                    ct["evidence_id"],
                    ct["url"],
                    ct["title"],
                    ct["page"],
                    ct["section"],
                ):
                    continue
                if not c.active or not official_url(c.url, c.source):
                    continue
                if mark:
                    if not (quote.endswith("”") and supported(row, quote[:-1])):
                        continue
                elif c.title not in msg or not safe(c.title, c.url):
                    continue
                if c.resolved_url not in (None, "", c.url) and not (
                    selected and same_locator(selected[0], row)
                ):
                    continue
                found.append(row)
        if not found:
            raise ValueError("Missing support for " + label)
        selected.append(found[0])
    assert selected
    return [
        [
            ref,
            key(r.id),
            key(r.citations[0].version),
            r.verification,
            "span" if mark else "title",
        ]
        for ref, r in zip(b["citations"], selected, strict=True)
    ]


def evaluate(q, app, tr, db):
    tr.calls.clear()
    tr.items = []
    tr.elapsed = 0
    r = rc.evaluate_case(
        {
            **q,
            "expect": {k: v for k, v in q["expect"].items() if k != "retrieval_topic"},
        },
        app,
        db,
    )
    a = app.last_answer
    r.update(answer=a, effective_context=app.last_context)
    checks = rc.score(q, r, db)["checks"]
    refs = {c["id"]: c for c in a["citations"]}
    support = [attest(b, refs, tr.items) for b in a["blocks"]]
    meta = {
        label: [version, review]
        for group in support
        for label, _, version, review, _ in group
    }
    links = [
        [k, c["title"], c["url"], c["page"], c["section"], meta[k]]
        for k, c in refs.items()
    ]
    return {
        "review_key": review_key(q["query"], a),
        "checks": checks,
        "passed": False not in checks.values(),
        "support": support,
        "answer_digest": key(a["answer"]),
        "status": a["status"],
    }, {"question": q["query"], "answer": a["answer"], "links": links}


def delta(base, records):
    result = {}

    def yes(r, metric):
        return r["passed"] if metric == "grounding" else r["checks"][metric]

    for m in ("grounding", "claim", "supporting_source"):
        old = {i for i in records if yes(base[i], m)}
        new = {i for i in records if yes(records[i], m)}
        result[m] = {
            "before": len(old),
            "after": len(new),
            "gain": sorted(new - old),
            "loss": sorted(old - new),
        }
    return result


def run(*, replay=False):
    dest = HERE.parents[1] / "data/reports/grounded-final-review"
    output = HERE / "grounded-final.json"
    if replay:
        dest = dest.with_name("grounded-replay")
        output = dest / "results.json"
    if dest.exists() or output.exists():
        raise FileExistsError(
            "Keep previous reports and choose a fresh output location."
        )
    baseline = {
        name: {x["id"]: x for x in read(name)} for name in ("section4", "reader")
    }
    result = {}
    answers = {}
    db = rc.connect()
    try:
        tr = Capture(db)
        app = Grounded(tr, rc.Settings())
        with patch.object(service, "detect", refined_form):
            for q in fixture():
                if q["component"] != "grounding":
                    continue
                i = q["id"]
                for prev in baseline.values():
                    assert prev[i]["question"] == key(q["query"])
                    assert prev[i]["expected"] == sorted(
                        {key(x["version_id"]) for x in q["expect"]["evidence"]}
                    )
                try:
                    record, packet = evaluate(q, app, tr, db)
                except Exception as e:
                    raise RuntimeError(i) from e
                ref = baseline["section4"][i]
                assert all(
                    v == ref["checks"][k]
                    for k, v in record["checks"].items()
                    if k not in ("claim", "supporting_source")
                ), i
                assert record["status"] == ref["status"], i
                result[i] = record
                k = record["review_key"]
                assert k not in answers or answers[k] == packet
                answers[k] = packet
    finally:
        db.dispose()
    assert len(result) == 70
    pairs = {name: delta(prev, result) for name, prev in baseline.items()}
    print(pairs, len(answers))
    dest.mkdir()
    for tag in ("a", "b"):
        keys = list(answers)
        SystemRandom().shuffle(keys)
        with (dest / f"{tag}.jsonl").open("x", encoding="utf8") as f:
            for n, k in enumerate(keys, 1):
                print(
                    json.dumps(
                        {"n": n, "review_key": k, **answers[k]}, ensure_ascii=False
                    ),
                    file=f,
                )
    with output.open("x") as f:
        json.dump({"cases": result, "paired": pairs}, f, indent=2)
        print(file=f)


if __name__ == "__main__":
    from argparse import ArgumentParser

    parser = ArgumentParser()
    parser.add_argument(
        "--replay",
        action="store_true",
        help="Save in the ignored grounded-replay directory; never overwrite a saved run.",
    )
    run(replay=parser.parse_args().replay)

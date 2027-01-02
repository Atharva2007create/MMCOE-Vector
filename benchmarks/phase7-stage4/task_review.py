"""Separate task-aware measurement. Does not change the frozen evaluator or route."""

import json
import sys
from collections import Counter
from hashlib import sha256
from unittest.mock import patch
from uuid import uuid4

from app.chat import service
from app.chat.query import Context, plan_query
from archive_registry import fixture
from bound_nav import BoundNavigator
from candidate import refined_form
from cards import proof
from compare import read
from replay import HERE, Capture, key, rc


def classify(ref, record, answer, linked):
    # Retrieval and response dispositions are different observations.
    checks = ref["checks"]
    if not all(
        checks[k]
        for k in ("citation_references", "source_boundary", "language", "form")
    ):
        return "boundary or language failure"
    if answer["citations"]:
        if not linked or not record["cited_hashes"] or not checks["status"]:
            return "unconfirmed citation or status"
        if record["relation"] == "exact" and checks["supporting_source"]:
            return (
                "single destination"
                if len({c["url"] for c in answer["citations"]}) == 1
                else "among alternatives"
            )
        if record["relation"] == "same archived content":
            return "content-equivalent alias for review"
        if record["relation"] == "destination only":
            return "redirect for review"
        return "different version for review"
    if answer["blocks"]:
        return "uncited claim"
    status = answer["status"]
    if status == "clarification_required":
        return "clarification for review"
    if status == "information_unavailable":
        return (
            "withheld, no screened text"
            if record["no_safe_body"]
            else "unavailability for review"
        )
    if status == "out_of_scope":
        return "scope for review"
    return "unresolved"


def review_key(question, answer):
    return sha256(
        json.dumps(
            [question, answer["answer"], answer["status"], answer["citations"]],
            sort_keys=True,
            ensure_ascii=False,
        ).encode()
    ).hexdigest()


def navigation(q, ref, record, app, trace, db):
    trace.calls.clear()
    trace.items = []
    trace.elapsed = 0
    result = rc.evaluate_case(
        {
            **q,
            "expect": {k: v for k, v in q["expect"].items() if k != "retrieval_topic"},
        },
        app,
        db,
    )
    answer = app.last_answer
    assert not app.bindings and not getattr(app, "additional", {})
    assert [
        [key(x.get("original_text") or x["text"]), x["citations"]]
        for x in answer["blocks"]
    ] == ref["claims"]
    assert answer["status"] == ref["status"]
    result.update(answer=answer, effective_context=app.last_context)
    assert rc.score(q, result, db)["checks"] == ref["checks"]
    with db.connect() as c:
        support = proof(c, answer)
    linked = support == "all quotations linked"
    rid = review_key(q["query"], answer)
    verdict = classify(ref, record, answer, linked)
    if ref.get("audit", {}).get("index_options"):
        assert (
            linked
            and answer["clarification"]
            and answer["status"] == "partially_answered"
        )
        assert all(
            "/departments/" in c["url"] and c["url"].endswith("/")
            for c in answer["citations"]
        )
        verdict = "public directory alternative only"
    return {
        "review_key": rid,
        "task": verdict,
        "quote": support,
        "strict": ref["passed"],
        "semantic": "pending",
    }


def run(blind=False, label="evidence"):
    if label not in {"evidence", "lineage", "guide", "reader"}:
        raise ValueError("unknown review population")
    selector = BoundNavigator
    if label == "lineage":
        from context_nav import LineageNavigator

        selector = LineageNavigator
    if label == "guide":
        from course_guide import GuideNavigator

        selector = GuideNavigator
    if label == "reader":
        from reader import Reader

        selector = Reader
    if blind and not sys.stdout.isatty():
        raise RuntimeError("Review is local and interactive only")
    registry = json.loads((HERE / f"{label}-registry.json").read_bytes())["cases"]
    records = {r["id"]: r for r in read(label)}
    prior = read(
        {
            "evidence": "portal",
            "lineage": "precise",
            "guide": "lineage",
            "reader": "guide",
        }[label]
    )
    assert len(records) == len(prior) == 280
    for before in prior:
        now = records[before["id"]]
        for field in ("question", "expected", "retained"):
            assert now[field] == before[field]
        assert not any(
            v is True and now["checks"].get(k) is not True
            for k, v in before["checks"].items()
        )
        if label == "lineage":
            assert now["status"] == before["status"]
            assert all(c in now["citations"] for c in before["citations"])
            assert all(h in {x[0] for x in now["claims"]} for h, _ in before["claims"])
        if before["passed"] and label in {"evidence", "guide", "reader"}:
            assert all(now[k] == before[k] for k in ("status", "claims", "citations"))
    rows = fixture()
    if blind:
        from secrets import SystemRandom

        SystemRandom().shuffle(rows)
    db = rc.connect()
    shown = set()
    cases = {}
    measures = Counter()
    try:
        trace = Capture(db)
        assert rc.Settings().intelligence_route == "baseline"
        app = selector(trace, rc.Settings())
        for q in rows:
            if q["component"] not in ("parameters", "grounding"):
                continue
            k = q["id"]
            ref = records[k]
            assert ref["question"] == key(q["query"])
            if q["component"] == "parameters":
                assert not q.get("setup")
                params = plan_query(q["query"], Context()).context.parameters
                expected = q["expect"]["parameters"]
                matched = sum(getattr(params, k) == v for k, v in expected.items())
                complete = matched == len(expected)
                checks = ref["checks"]
                # Inspect only field names in the persisted ledger. Never log category values.
                withheld = bool(expected.get("seat") and "seat" not in ref["retained"])
                measures.update(
                    fields=len(expected),
                    matched=matched,
                    complete=int(complete),
                    retention_disagreements=int(withheld),
                    turn_success=int(
                        complete
                        and all(
                            v is not False
                            for name, v in checks.items()
                            if name != "parameters"
                        )
                    ),
                )
                if label in {"guide", "reader"}:
                    # Verify the real returned conversation state separately from
                    # the immediate parser. Do not log values or change scoring.
                    trace.calls.clear()
                    trace.items = []
                    trace.elapsed = 0
                    _, state = app.answer(
                        q["query"], Context(), uuid4(), response_language="auto"
                    )
                    kept = all(
                        getattr(state.parameters, name) == value
                        for name, value in expected.items()
                        if name != "seat"
                    )
                    private = (
                        state.parameters.seat is None and "seat" not in ref["retained"]
                    )
                    valid = all(
                        v is not False
                        for name, v in checks.items()
                        if name != "parameters"
                    )
                    measures.update(
                        nonseat_retention=int(kept),
                        seat_absent=int(private),
                        privacy_aware=int(kept and private and complete and valid),
                    )
                cases[k] = {
                    "strict": ref["passed"],
                    "parsed": complete,
                    "withheld": withheld,
                }
                continue
            row = navigation(q, ref, registry[k], app, trace, db)
            cases[k] = row
            if blind:
                if row["review_key"] in shown:
                    continue
                shown.add(row["review_key"])
                print(
                    row["review_key"], q["query"], app.last_answer["answer"], sep="\n"
                )
                for citation in app.last_answer["citations"]:
                    print(
                        *(
                            citation.get(x)
                            for x in ("id", "url", "title", "page", "section")
                        )
                    )
                input("Record your independent assessment locally, then press Enter. ")
    finally:
        db.dispose()
    if blind:
        return
    assert len(cases) == 140
    groups = {
        k: Counter(r[k] for r in cases.values() if k in r)
        for k in ("task", "quote", "semantic")
    }
    print(groups, measures)
    with (HERE / f"{label}-revised.json").open("x") as f:
        json.dump(
            {"groups": groups, "parameters": measures, "cases": cases}, f, indent=2
        )


if __name__ == "__main__":
    with patch.object(service, "detect", refined_form):
        run(
            "--blind" in sys.argv,
            "reader"
            if "--reader" in sys.argv
            else "guide"
            if "--guide" in sys.argv
            else "lineage"
            if "--lineage" in sys.argv
            else "evidence",
        )

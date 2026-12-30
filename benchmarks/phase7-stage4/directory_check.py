"""Check private directory quotations and ephemeral parameters, without storing answer text."""

import json
from collections import Counter
from unittest.mock import patch

from app.chat import service
from app.chat.query import Context, plan_query
from candidate import refined_form
from cards import proof
from compare import read
from directory_nav import DirectoryNavigator
from replay import HERE, Capture, key, rc


def run(label="directory", selector=DirectoryNavigator):
    reference = {r["id"]: r for r in read(label)}
    db = rc.connect()
    counts = Counter()
    try:
        trace = Capture(db)
        app = selector(trace, rc.Settings())
        for row in json.loads(
            (
                HERE.parents[1] / "data/reports/phase7h-component-scenarios.json"
            ).read_bytes()
        ):
            if row["component"] not in ("grounding", "parameters"):
                continue
            ref = reference[row["id"]]
            assert ref["question"] == key(row["query"])
            if row["component"] == "parameters":
                assert not row.get("setup")
                pp = plan_query(row["query"], Context()).context.parameters
                expected = row["expect"]["parameters"]
                matched = sum(getattr(pp, k) == v for k, v in expected.items())
                counts["fields"] += len(expected)
                counts["fields matched"] += matched
                counts["complete direct parses"] += int(matched == len(expected))
                if not ref["passed"]:
                    assert pp.seat and pp.seat == row["expect"]["parameters"]["seat"]
                    assert "seat" not in ref["retained"]
                    assert (
                        ref["checks"]["numeric"] and ref["checks"]["supporting_source"]
                    )
                    counts["seat extracted and withheld"] += 1
                continue
            trace.calls.clear()
            trace.items = []
            trace.elapsed = 0
            result = rc.evaluate_case(
                {
                    **row,
                    "expect": {
                        k: v for k, v in row["expect"].items() if k != "retrieval_topic"
                    },
                },
                app,
                db,
            )
            answer = app.last_answer
            assert not getattr(app, "additional", {})
            assert ref["claims"] == [
                [key(b.get("original_text") or b["text"]), b["citations"]]
                for b in answer["blocks"]
            ], row["id"]
            result.update(answer=answer, effective_context=app.last_context)
            assert rc.score(row, result, db)["checks"] == ref["checks"], row["id"]
            with db.connect() as conn:
                verdict = proof(conn, answer)
            assert verdict in ("no citation", "all quotations linked"), row["id"]
            counts[verdict] += 1
        assert counts["no citation"] + counts["all quotations linked"] == 70
        print(dict(counts))
    finally:
        db.dispose()


if __name__ == "__main__":
    with patch.object(service, "detect", refined_form):
        run()

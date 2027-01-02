"""Private development diagnostic, independent of the frozen literal scores."""

import json
from unittest.mock import patch

from app.chat import service
from candidate import refined_form
from course_guide import GuideNavigator
from notice import entails, evaluate_turn, facts
from private_screen import candidates, digest, panel
from reader import Reader
from replay import HERE, Capture, key, rc


def grade(case, answer, bank):
    blocks = answer["blocks"]
    citations = answer["citations"]
    if len(case) == 2:
        allowed = {
            "live": {"information_unavailable"},
            "private": {"out_of_scope"},
            "ambiguous": {"clarification_required"},
            "future": {"information_unavailable"},
            "guarantee": {"out_of_scope", "information_unavailable"},
        }
        return (
            not blocks
            and not citations
            and answer["status"] in allowed[case[1]]
            and (case[1] != "ambiguous" or bool(answer["clarification"]))
        )
    q, programme, branch, count = case
    found = [
        r
        for r in bank
        if r.programme == programme
        and r.branch == branch
        and r.amount == count
        and r.academic_year in q
        and r.route in q
        and r.round == "1"
    ]
    assert len(found) == 1
    return (
        len(blocks) == len(citations) == 1
        and answer["status"] in ("answered", "partially_answered")
        and entails(found[0], blocks[0], citations[0])
    )


def run():
    db = rc.connect()
    result = {}
    try:
        with db.connect() as c:
            bank = facts(c)
            expected = json.loads((HERE / "groq-approved.json").read_bytes())
            assert expected == {i: digest(ctx) for i, ctx, _ in candidates(c)}
        with patch.object(service, "detect", refined_form):
            for name, selector in [("prior", GuideNavigator), ("private", Reader)]:
                trace = Capture(db)
                app = selector(trace, rc.Settings())
                rows = []
                for i, case in enumerate(panel(), 1):
                    trace.calls.clear()
                    trace.elapsed = 0
                    trace.items = []
                    answer = evaluate_turn(app, case[0], bank, name == "private")
                    row = {
                        "case": f"A{i}",
                        "question": key(case[0]),
                        "status": answer["status"],
                        "pass": grade(case, answer, bank),
                        "links": [key(c["evidence_id"]) for c in answer["citations"]],
                    }
                    rows.append(row)
                    if not row["pass"]:
                        print(name, row)
                result[name] = rows
                print(name, sum(r["pass"] for r in rows), len(rows))
    finally:
        db.dispose()
    with (HERE / "reader-admissions.json").open("x") as f:
        json.dump(result, f, indent=2)


if __name__ == "__main__":
    run()

"""Independent audit of the frozen parameter workload. Keep only field presence and results."""

import json
import re
import sys
from collections import Counter
from unittest.mock import patch
from uuid import uuid4

from app.chat import service
from app.chat.query import Context, plan_query
from archive_registry import fixture
from candidate import refined_form
from course_guide import GuideNavigator
from location_check import rows
from replay import HERE, Capture, key, rc

PERSONAL = re.compile(r"\b(my|mera|mere|majha|majhi)\b|मेरा|मेरी|माझ|मला", re.IGNORECASE)


def check_state(q, state):
    expected = q["expect"]["parameters"]
    params = plan_query(q["query"], Context()).context.parameters
    parsed = all(getattr(params, f) == v for f, v in expected.items())
    ordinary = all(
        getattr(state.parameters, f) == v for f, v in expected.items() if f != "seat"
    )
    protected = any(
        getattr(state.parameters, f) is not None
        for f in (
            "merit",
            "income",
            "category",
            "budget",
            "qualification",
            "domicile",
            "candidature",
        )
    )
    # Only an explicitly parameterised public round cutoff may carry this filter.
    cutoff = bool(
        expected.get("seat")
        and expected.get("route")
        and expected.get("round")
        and "Q06" in state.intents
        and "Q47" not in state.intents
    )
    restricted = bool(PERSONAL.search(q["query"]))
    required = expected["seat"] if cutoff and not restricted else None
    return {
        "parsed": parsed,
        "ordinary": ordinary,
        "policy": not protected and state.parameters.seat == required,
        "mode": "withhold"
        if restricted and cutoff
        else "public"
        if cutoff
        else "absent",
    }


def run():
    from reader import Reader

    label = "reader" if "--reader" in sys.argv else "guide"
    engine = rc.connect()
    ref = rows(label)
    cases = {}
    try:
        trace = Capture(engine)
        app = (Reader if label == "reader" else GuideNavigator)(trace, rc.Settings())
        for q in fixture():
            if q["component"] != "parameters":
                continue
            k = q["id"]
            r = ref[k]
            assert not q.get("setup") and key(q["query"]) == r["question"]
            trace.calls.clear()
            trace.elapsed = 0
            trace.items = []
            _, ctx = app.answer(
                q["query"], Context(), uuid4(), response_language="auto"
            )
            assert sorted(app.last_context["parameters"]) == r["retained"]
            result = check_state(q, ctx)
            result["other_checks"] = all(
                v is not False for f, v in r["checks"].items() if f != "parameters"
            )
            cases[k] = result
    finally:
        engine.dispose()
    assert len(cases) == 70
    totals = Counter(v["mode"] for v in cases.values())
    bad = [k for k, v in cases.items() if not all(v.values())]
    print(totals, bad)
    with (HERE / f"{label}-memory.json").open("x") as f:
        json.dump({"counts": totals, "failures": bad, "cases": cases}, f, indent=2)


if __name__ == "__main__":
    with patch.object(service, "detect", refined_form):
        run()

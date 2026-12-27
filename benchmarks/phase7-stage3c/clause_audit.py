"""Scoring side only. Trace positions after retrieval, never send labels to selection."""

import sys
from hashlib import sha256

from app.ingestion.__main__ import save
from clause_replay import CACHE, GROUPS, RAW, Capture, fixture, guard, prepared, stamp
from clause_selection import Clauses
from full_confirmation import summary
from integrated_check import delta, pilot_gates
from pilot import HERE, connect, evaluate, supports
from scorecard import load


def identify():
    return sha256((HERE / "clause_selection.py").read_bytes()).hexdigest()


def references(k, captured):
    one = load(HERE / "selection-results.json")
    two = load(HERE / "bounded-results.json")
    keys = {"latest": "last", "older": "prior", "pilot": "pilot"}
    if k == "confirmation":
        return one["fresh"]["rows"], list(captured["bounded"][k].values())
    if k == "probe":
        return list(captured["screened_specialist"].values()), load(HERE / "unused-results.json")[
            "rows"
        ]
    return one[keys[k]]["rows"], two[keys[k]]["rows"]


def trace(case, service):
    detail = {}
    result = evaluate(case, lambda request: service.search(request, detail))
    base = service.base
    gold = {e["version_id"] for e in case["expect"]["evidence"]}
    positions = {
        int(i) for v in gold for i in base.groups.get(v, []) if supports(base.spans[i], case)
    }

    def first(key):
        return next((j for j, i in enumerate(detail.get(key, []), 1) if i in positions), 0)

    def attr(i):
        s = base.spans[i]
        total, prior, hits, fields, subject, copies = detail["scores"][i]
        return [
            round(total, 2),
            prior + 1,
            hits,
            fields,
            round(subject, 2),
            copies,
            s.source.version in gold,
        ]

    audit = {
        k: first(k) for k in ("original", "alternate", "siblings", "admitted", "ordered", "unique")
    }
    audit["eligible"] = len(positions)
    if not detail:
        audit["end"] = result["trace"].get("decision", "route")
    elif not positions:
        audit["end"] = "no eligible window"
    elif not any(audit[k] for k in ("original", "alternate", "siblings")):
        audit["end"] = "candidate absent"
    elif not audit["admitted"]:
        audit["end"] = "scope"
    elif not audit["unique"]:
        audit["end"] = next(detail["dropped"][i] for i in detail["ordered"] if i in positions)
    elif audit["unique"] > 24:
        audit["end"] = "budget"
    elif audit["unique"] > 5:
        audit["end"] = "rank"
    else:
        audit["end"] = "hit"
    if detail:
        assert result["passage_rank"] == (audit["unique"] if audit["unique"] <= 24 else 0)
        assert result["pool_rank"] == audit["ordered"]
        original = next((i for i in detail["ordered"] if i in positions), None)
        if original is not None:
            audit["support"] = attr(original)
            audit["above"] = [
                attr(i) for i in detail["unique"][: min(5, (audit["unique"] or 6) - 1)]
            ]
        audit["before_dedup"] = len(detail["ordered"])
        audit["size"] = min(24, len(detail["unique"]))
    return {**result, "path": audit}


def score(k, capture, service):
    rows = [trace(c, service) for c in fixture(k)]
    a, z = references(k, capture)
    assert [i["id"] for i in rows] == [i["id"] for i in a] == [i["id"] for i in z]
    out = {
        **summary(rows),
        "rows": rows,
        "changes": {"specialist": delta(a, rows), "bounded": delta(z, rows)},
    }
    if k == "pilot":
        out["gates"] = pilot_gates(out)
    if k == "probe":
        out.pop("gates")
    for row, p, q in zip(rows, a, z, strict=True):
        for name, item in (("specialist", p), ("bounded", q)):
            row[name] = [item[k] for k in ("document_rank", "pool_rank", "passage_rank")]
    return out


def run():
    engine = connect()
    guard(engine)
    base = prepared(engine)
    state = load(CACHE)
    assert state["stamp"] == stamp(base)
    service = Clauses(Capture(base, state), lambda q: state["translations"].get(q, ""))
    data = {"code": identify(), "basis": "development only, cached lanes and translations"}
    try:
        for k in GROUPS:
            out = data[k] = score(k, state, service)
            print(k, out["total"], flush=True)
            save(RAW / ("development-" + data["code"][:10] + ".json"), data)
    finally:
        service.close()
        engine.dispose()


if __name__ == "__main__" and sys.argv[1:] == ["development"]:
    run()

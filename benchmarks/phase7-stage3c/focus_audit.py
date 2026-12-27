"""Stage 3 paired audit. Only the evaluator reads reference IDs and labels."""

import json
from hashlib import sha256

from clause_replay import RAW, fixture
from clause_verify import LOCK
from clause_verify import identity as frozen
from full_confirmation import summary
from integrated_check import pilot_gates
from pilot import HERE, evaluate, supports
from scorecard import load

KEYS = ("document_rank", "pool_rank", "passage_rank")
DEV = ("latest", "confirmation", "older", "pilot")
LEDGER = HERE / "focus-paired.json"


def signature():
    return sha256((HERE / "focus_selector.py").read_bytes()).hexdigest()


def ranks(row):
    return [row[k] for k in KEYS]


def measure(case, service):
    t = {}
    row = evaluate(case, lambda req: service.search(req, t))
    if not t:
        row["audit"] = {"end": row["trace"]["decision"]}
        return row
    base = service.base
    versions = {v["version_id"] for v in case["expect"]["evidence"]}
    gold = {i for v in versions for i in base.groups.get(v, []) if supports(base.spans[i], case)}

    def rank(key):
        return next((j for j, i in enumerate(t.get(key, []), 1) if i in gold), 0)

    audit = {
        key: rank(key)
        for key in (
            "original",
            "alternate",
            "siblings",
            "extensions",
            "admitted",
            "ordered",
            "unique",
            "slots",
        )
    }
    top = t["unique"][:5]
    ordered = audit["ordered"]
    position = audit["unique"]
    assert position * (position <= 24) == row["passage_rank"] and ordered == row["pool_rank"]
    audit["end"] = (
        "no screened window"
        if not gold
        else "not retrieved"
        if not any(audit[x] for x in ("original", "alternate", "siblings", "extensions"))
        else "scope"
        if not audit["admitted"]
        else "dedup"
        if not position
        else "budget"
        if position > 24
        else "order"
        if position > 5
        else "hit"
    )
    audit["windows"] = min(len(t["unique"]), 24)
    audit["same_version_in_five"] = sum(base.spans[i].source.version in versions for i in top)
    if "priority" in t:
        audit["priority"] = [round(t["priority"].get(i, 0), 2) for i in top]
        if ordered:
            audit["support"] = round(t["priority"].get(t["ordered"][ordered - 1], 0), 2)
    audit["membership"] = sha256(",".join(map(str, sorted(t["ordered"]))).encode()).hexdigest()[:16]
    row["audit"] = audit
    return row


def summarize(rows, k):
    group = summary(rows)
    if k == "pilot":
        group["gates"] = pilot_gates(group)
        group["gates"].pop("p95")
    elif k in DEV:
        group["gates"]["pool"] = group["total"]["pool"] >= 67
    else:
        group.pop("gates")
    return group


def replay(service, group="latest"):
    assert frozen() == load(LOCK)
    cohort = fixture(group)
    rows = [measure(case, service) for case in cohort]
    data = summarize(rows, group)
    del data["ms"]
    for y in rows:
        for k in ("latency_ms", "client_cpu_ms"):
            y.pop(k)
    output = RAW / f"focus-{group}-{service.phase}-{signature()[:10]}.json"
    data.update(rows=rows, code=signature(), phase=service.phase)
    if not output.exists():
        output.write_text(json.dumps(data), encoding="utf8")
    else:
        assert data == load(output)
    print(output.name, data["total"], flush=True)

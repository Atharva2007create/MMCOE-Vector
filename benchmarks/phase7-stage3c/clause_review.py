"""Audit the exposed controls and verify the original 70 with the live runtime."""

import json
import sys
from collections import Counter
from hashlib import sha256

from bounded_selection import blocked
from clause_audit import identify, trace
from clause_replay import GROUPS, RAW, fixture, guard, prepared
from clause_selection import Clauses
from clause_verify import LOCK, identity
from cpu_profile import parallel_translator
from full_confirmation import summary
from pilot import HERE, connect, supports
from scorecard import load

PAIRS = HERE / "clause-paired.json"
LIVE = HERE / "clause-control.json"
KEYS = ("document_rank", "pool_rank", "passage_rank")
LIMITS = {"doc30": (0, 30), "doc5": (0, 5), "pool": (1, 100000), "package": (2, 24), "p5": (2, 5)}


def write(file, data):
    with file.open("x", encoding="utf8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")


def paired():
    dev = load(RAW / ("development-" + identify()[:10] + ".json"))
    assert dev["code"] == identify()
    out = {"basis": dev["basis"], "code": dev["code"], "columns": KEYS, "limits": LIMITS}
    for group in GROUPS:
        cohort = dev[group]
        rows = cohort["rows"]
        assert [q["id"] for q in rows] == [q["id"] for q in fixture(group)]
        for row in rows:
            row["clauses"] = [row[k] for k in KEYS]
            for k in (*KEYS, "latency_ms", "client_cpu_ms"):
                del row[k]
            for name in ("bounded", "specialist"):
                _, pool, rank = row[name]
                if pool and not rank:
                    # All observed omissions follow position 24. The historical
                    # ledger does not say which earlier windows were duplicates.
                    assert pool > 24
        totals = {}
        changes = {}
        for key in ("specialist", "bounded", "clauses"):
            totals[key] = {}
            changes[key] = {}
            for metric, (idx, cap) in LIMITS.items():

                def hits(name):
                    return {q["id"] for q in rows if 0 < q[name][idx] <= cap}

                before = hits(key)
                after = hits("clauses")
                totals[key][metric] = len(before)
                if key != "clauses":
                    changes[key][metric] = dict(
                        gained=sorted(after - before), lost=sorted(before - after)
                    )
                assert len(after) == cohort["total"][metric]
        gates = cohort.get("gates", {}).copy()
        gates.pop("p95", None)
        if len(rows) == 70:
            gates["pool"] = totals["clauses"]["pool"] >= 67
        out[group] = dict(
            totals=totals, changes=changes, form=cohort["form"], gates=gates, rows=rows
        )
    write(PAIRS, out)


class Inspected(Clauses):
    """Keep private excerpts out of the report. Log only offsets and short identifiers."""

    def search(self, request, record):
        outcome = super().search(request, record)
        self.detail = record
        return outcome

    def compare(self, case):
        info = self.detail

        def info_for(i):
            p = self.base.spans[i]
            assert not blocked(p)
            return [
                p.source.version[:12],
                sha256(str(p.row.id).encode()).hexdigest()[:12],
                p.start,
                p.end,
            ]

        ix = next((i for i in info.get("ordered", []) if supports(self.base.spans[i], case)), None)
        if ix is None:
            return {}
        selected = info["unique"][:5]
        return dict(support=info_for(ix), leading=[info_for(i) for i in selected])


def comparators(base, translate):
    """Run each historical control once on the new questions, never the candidate."""
    from functools import lru_cache

    from bounded_selection import Bounded
    from clause_replay import Capture
    from clause_verify import FILE, RESULTS
    from pair_models import PairModel
    from passage_choice import PassageChoice
    from pilot import evaluate

    target = HERE / "clause-comparators.json"
    original = load(RESULTS)
    assert original["identity"] == identity() and original["complete"]
    names = [q["id"] for q in original["probe"]["rows"]]
    cases = load(FILE)["cases"]
    assert names == [q["id"] for q in cases]
    lanes = Capture(base, {"lanes": {}})
    cached = lru_cache(maxsize=14)(translate)
    latest = Bounded(lanes, cached)
    try:
        controls = {
            "bounded": latest,
            "screened_specialist": PassageChoice(
                lanes, PairModel("l2", tokens=96), cached, budget=18
            ),
        }
        out = {"basis": "Shared screened archive. Lanes and translations reused. Quality only."}
        for name, method in controls.items():
            rows = [evaluate(q, method) for q in cases]
            for row in rows:
                row.pop("latency_ms")
                row.pop("client_cpu_ms")
            out[name] = rows
        write(target, out)
    finally:
        latest.close()


def control():
    reference = load(PAIRS)["confirmation"]["rows"]
    assert not LIVE.exists()
    cases = fixture("confirmation")
    assert len(cases) == 70 and set(Counter(q["form"] for q in cases).values()) == {10}
    ledger = RAW / ("clause-control-" + identify()[:10] + ".jsonl")
    rows = (
        [json.loads(line) for line in ledger.read_text(encoding="utf8").splitlines()]
        if ledger.exists()
        else []
    )
    assert [r["id"] for r in rows] == [c["id"] for c in cases[: len(rows)]]
    engine = connect()
    service = None
    try:
        guard(engine)
        service = Inspected(prepared(engine), parallel_translator())
        with ledger.open("a", encoding="utf8") as f:
            for case in cases[len(rows) :]:
                row = trace(case, service)
                if not 0 < row["passage_rank"] <= 5:
                    row["windows"] = service.compare(case)
                f.write(json.dumps(row) + "\n")
                f.flush()
                rows.append(row)
        result = summary(rows)
        changed = []
        for r, old in zip(rows, reference, strict=True):
            assert r["id"] == old["id"]
            if [r[k] for k in KEYS] != old["clauses"]:
                changed.append(r["id"])
        result["gates"]["pool"] = result["total"]["pool"] >= 67
        guard(engine)
        print(result["total"], changed, flush=True)
        write(
            LIVE,
            dict(
                **result,
                rows=rows,
                changed_ranks=changed,
                identity=identity(),
                snapshot_matches=True,
                pool_after=engine.pool.checkedout(),
            ),
        )
        comparators(service.base, service.translator)
        guard(engine)
    finally:
        if service:
            service.close()
        engine.dispose()


if __name__ == "__main__":
    if identity() != load(LOCK):
        raise ValueError("Frozen selector required")
    {"paired": paired, "control": control}[sys.argv[1]]()

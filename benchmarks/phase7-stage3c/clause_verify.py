"""Freeze before qualification. Development results and first attempts stay separate."""

import json
import os
import sys
from collections import Counter
from hashlib import sha256
from unittest.mock import patch

import full_confirmation as suite
from clause_audit import identify, trace
from clause_replay import GROUPS, fixture, guard, prepared
from clause_selection import Clauses
from cpu_profile import parallel_translator
from integrated_check import checked_recovery
from models import peak_rss_bytes
from pilot import HERE, connect, supports
from scorecard import load
from verify_bounded import RAW, signature

FILE = HERE / "clause-probe.json"
LOCK = HERE / "clause-freeze.json"
RESULTS = HERE / "clause-results.json"


def identity():
    return dict(
        core=signature(),
        selection=identify(),
        fixtures={
            f: sha256((HERE / (f + ".json")).read_bytes()).hexdigest()
            for f in (*GROUPS.values(), "clause-probe")
        },
        driver=sha256(
            b"".join(
                (HERE / (f + ".py")).read_bytes()
                for f in ("clause_replay", "clause_audit", "clause_verify", "cpu_profile")
            )
        ).hexdigest(),
        gates={**suite.GATES, "pool": 67, "p95_ms_below": 2000, "workload": 133},
        wait="PASSIVE",
        workers=2,
        intra_threads=1,
    )


def freeze():
    with LOCK.open("x", encoding="utf8", newline="\n") as f:
        json.dump(identity(), f, indent=2)
        f.write("\n")


def diagnostic(service):
    cases = load(FILE)["cases"]
    assert Counter(q["form"] for q in cases) == dict.fromkeys(suite.FORMS, 2)
    versions = {a["version_id"] for q in cases for a in q["expect"]["evidence"]}
    assert len(versions) == 14
    for group in GROUPS:
        assert versions.isdisjoint(
            a["version_id"] for q in fixture(group) for a in q["expect"]["evidence"]
        )
    ledger = RAW / "clause-probe-attempt.jsonl"
    rows = []
    for case in cases:
        # Validate original answerability without using expected support in ranking.
        sources = case["expect"]["evidence"]
        if not any(
            supports(s, case)
            for a in sources
            for s in service.base.original.get(a["version_id"], [])
        ):
            print("Ineligible anchor retained", case["id"], flush=True)
    if ledger.exists():
        rows = [json.loads(s) for s in ledger.read_text(encoding="utf8").splitlines()]
        assert [r["id"] for r in rows] == [c["id"] for c in cases[: len(rows)]]
    with ledger.open("a", encoding="utf8") as f:
        for case in cases[len(rows) :]:
            row = trace(case, service)
            f.write(json.dumps(row) + "\n")
            f.flush()
            rows.append(row)
    out = suite.summary(rows)
    out.pop("gates")
    return dict(rows=rows, **out)


def run():
    if identity() != load(LOCK):
        raise ValueError("Revision mismatch")
    if (
        any(
            os.environ.get(k) != "1"
            for k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS")
        )
        or os.environ.get("OMP_WAIT_POLICY") != "PASSIVE"
    ):
        raise ValueError("Incorrect CPU profile")
    data = (
        load(RESULTS)
        if RESULTS.exists()
        else dict(identity=identity(), runs={}, cost=0, hosted_requests=0)
    )
    if data["identity"] != identity() or data.get("complete"):
        raise ValueError("Revision mismatch or complete")
    engine = connect()
    service = None
    try:
        guard(engine)
        base = prepared(engine)
        service = Clauses(base, parallel_translator())
        print("Loaded", len(base.spans), flush=True)
        with patch.object(suite, "OUTPUT", RESULTS):
            if "probe" not in data:
                data["probe"] = diagnostic(service)
                print("New diagnostic", data["probe"]["total"], flush=True)
                suite.save_state(data)
            suite.reliability(engine, service, data)
            if "recovery" not in data:
                data["recovery"] = checked_recovery(engine, service)
            guard(engine)
            data.update(
                complete=True,
                snapshot_matches=True,
                peak_bytes=peak_rss_bytes(),
                pool_after=engine.pool.checkedout(),
            )
            suite.save_state(data)
    finally:
        if service:
            service.close()
        engine.dispose()


if __name__ == "__main__":
    {"freeze": freeze, "verify": run}[sys.argv[1]]()

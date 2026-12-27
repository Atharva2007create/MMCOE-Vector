"""Freeze one private candidate. No development tuning on the two diagnostic panels."""

import json
import os
import sys
from hashlib import sha256
from unittest.mock import patch

import full_confirmation as suite
from clause_replay import RAW, fixture, guard, prepared
from clause_verify import FILE, LOCK
from clause_verify import identity as base_identity
from cpu_profile import parallel_translator
from focus_audit import DEV, measure, signature, summarize
from focus_selector import Focus
from integrated import Integrated
from integrated_check import checked_recovery
from models import peak_rss_bytes
from pilot import HERE, connect
from scorecard import load

FREEZE = HERE / "focus-freeze.json"
RESULTS = HERE / "focus-results.json"


def identity():
    base = base_identity()
    if base != load(LOCK):
        raise ValueError("Changed baseline or fixtures")
    return {
        "selector": signature(),
        "source": base,
        "audit": sha256((HERE / "focus_audit.py").read_bytes()).hexdigest(),
        "runner": sha256((HERE / "focus_verify.py").read_bytes()).hexdigest(),
    }


def freeze():
    with FREEZE.open("x", encoding="utf8", newline="\n") as f:
        json.dump(identity(), f, indent=2)
        f.write("\n")


def panel(key, service):
    questions = load(FILE)["cases"] if key == "new" else fixture(key)
    path = RAW / ("focus-live-" + key + "-" + signature()[:10] + ".jsonl")
    rows = (
        [json.loads(line) for line in path.read_text(encoding="utf8").splitlines()]
        if path.exists()
        else []
    )
    assert [r["id"] for r in rows] == [q["id"] for q in questions[: len(rows)]]
    with path.open("a", encoding="utf8") as out:
        for case in questions[len(rows) :]:
            row = measure(case, service)
            out.write(json.dumps(row) + "\n")
            out.flush()
            rows.append(row)
    return {"rows": rows, **summarize(rows, key)}


def run(base=None):
    """Allow an already loaded live index, never captured lanes or translations."""
    if base is not None and type(base) is not Integrated:
        raise TypeError("A live index is required")
    ident = identity()
    if ident != load(FREEZE):
        raise ValueError("Changed frozen candidate")
    if os.getenv("OMP_WAIT_POLICY") != "PASSIVE" or any(
        os.getenv(key) != "1"
        for key in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS")
    ):
        raise ValueError("CPU profile")
    data = (
        load(RESULTS)
        if RESULTS.exists()
        else {"identity": ident, "runs": {}, "cost": 0, "hosted_requests": 0}
    )
    if data["identity"] != ident or data.get("complete"):
        raise ValueError("Mismatched or completed run")
    engine = connect() if base is None else base.engine
    service = None
    try:
        guard(engine)
        service = Focus(prepared(engine) if base is None else base, parallel_translator())
        print("Screened windows", len(service.base.spans), flush=True)
        with patch.object(suite, "OUTPUT", RESULTS):
            for key in (*DEV, "probe", "new"):
                if key not in data:
                    result = panel(key, service)
                    print(key, result["total"], result["ms"], flush=True)
                    data[key] = result
                    suite.save_state(data)
            suite.reliability(engine, service, data)
            if "recovery" not in data:
                data["recovery"] = checked_recovery(engine, service)
            guard(engine)
            data.update(
                complete=True,
                snapshot_matches=True,
                pool_after=engine.pool.checkedout(),
                peak_bytes=peak_rss_bytes(),
            )
            suite.save_state(data)
    finally:
        if service:
            service.close()
        engine.dispose()


if __name__ == "__main__":
    {"freeze": freeze, "verify": run}[sys.argv[1]]()

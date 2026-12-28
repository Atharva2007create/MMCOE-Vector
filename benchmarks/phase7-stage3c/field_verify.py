"""Check the private field selector against frozen fixtures and the prior live run."""

import os
from hashlib import sha256
from unittest.mock import patch

import focus_verify as prior
import full_confirmation as suite
import transfer_verify
from clause_replay import guard, prepared
from cpu_profile import parallel_translator
from field_selector import FieldSelector
from focus_audit import DEV
from pilot import HERE, connect
from scorecard import load


def signature():
    return sha256((HERE / "field_selector.py").read_bytes()).hexdigest()


def run(base=None):
    if base is not None and type(base) is not prior.Integrated:
        raise ValueError("Requires live base")
    if os.getenv("OMP_WAIT_POLICY") != "PASSIVE" or any(
        os.getenv(k) != "1"
        for k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS")
    ):
        raise ValueError("CPU profile")
    old = load(HERE / "transfer-results.json")
    assert (
        prior.identity() == load(prior.FREEZE)
        and transfer_verify.signature() == old["freeze"]
    )
    dest = HERE / "field-results.json"
    data = (
        load(dest)
        if dest.exists()
        else {"selector": signature(), "baseline": old["freeze"]}
    )
    if data["selector"] != signature() or data.get("complete"):
        raise ValueError("Changed or completed run")
    engine = connect() if base is None else base.engine
    svc = None
    try:
        guard(engine)
        svc = FieldSelector(
            prepared(engine) if base is None else base, parallel_translator()
        )
        with (
            patch.object(prior, "signature", signature),
            patch.object(suite, "OUTPUT", dest),
        ):
            suite.save_state(data)
            for k in ("new", *DEV):
                if k not in data:
                    data[k] = prior.panel(k, svc)
                    suite.save_state(data)
                print(k, data[k]["total"], data[k]["ms"], flush=True)
                for a, r in zip(old[k]["rows"], data[k]["rows"], strict=True):
                    if (
                        a["id"] != r["id"]
                        or r["privacy_failure"]
                        or r["source_conflict"]
                        or r["audit"].get("windows", 0) > 24
                    ):
                        raise ValueError("Panel or disclosure conflict")
                    if a["audit"].get("membership") != r["audit"].get("membership"):
                        print("Pool difference", k, r["id"])
            guard(engine)
            data.update(
                complete=True,
                snapshot_matches=True,
                pool_after=engine.pool.checkedout(),
            )
            suite.save_state(data)
    finally:
        if svc:
            svc.close()
        engine.dispose()


if __name__ == "__main__":
    run()

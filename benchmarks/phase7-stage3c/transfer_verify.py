"""Private transfer evaluation. Keep the original freeze and live ledgers immutable."""

import os
from hashlib import sha256
from unittest.mock import patch

import focus_verify as prior
import full_confirmation as suite
from clause_replay import guard, prepared
from cpu_profile import parallel_translator
from focus_audit import DEV
from pilot import HERE, connect
from scorecard import load
from transfer_selector import Transfer


def signature():
    return sha256(
        b"".join(
            (HERE / name).read_bytes()
            for name in ("transfer_selector.py", "transfer_verify.py")
        )
    ).hexdigest()


def run(base=None):
    if base is not None and type(base) is not prior.Integrated:
        raise TypeError("Expected live index")
    assert prior.identity() == load(prior.FREEZE)
    assert os.getenv("OMP_WAIT_POLICY") == "PASSIVE"
    assert all(
        os.getenv(k) == "1"
        for k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS")
    )
    file = HERE / "transfer-results.json"
    data = (
        load(file)
        if file.exists()
        else {"freeze": signature(), "baseline": prior.signature(), "runs": {}}
    )
    assert data["freeze"] == signature() and not data.get("complete")
    baseline = load(HERE / "focus-panels.json")
    engine = connect() if base is None else base.engine
    service = None
    try:
        guard(engine)
        service = Transfer(
            prepared(engine) if base is None else base, parallel_translator()
        )
        with (
            patch.object(suite, "OUTPUT", file),
            patch.object(prior, "signature", signature),
        ):
            suite.save_state(data)
            for key in (*DEV, "probe", "new"):
                if key not in data:
                    data[key] = prior.panel(key, service)
                    suite.save_state(data)
                result = data[key]
                print(key, result["total"], result["ms"], flush=True)
                for a, b in zip(baseline[key]["rows"], result["rows"], strict=True):
                    assert a["id"] == b["id"]
                    assert not b["privacy_failure"] and not b["source_conflict"]
                    if key in DEV:
                        for metric, limit in (
                            ("document_rank", 30),
                            ("document_rank", 5),
                            ("pool_rank", 99999),
                            ("passage_rank", 24),
                            ("passage_rank", 5),
                        ):
                            if 0 < a[metric] <= limit and not 0 < b[metric] <= limit:
                                raise ValueError((key, b["id"], metric, limit))
            with patch.object(suite, "RUNS", ("sequential-1", "users-5a", "users-5b")):
                suite.reliability(engine, service, data)
            guard(engine)
            data.update(
                complete=True,
                snapshot_matches=True,
                pool_after=engine.pool.checkedout(),
            )
            suite.save_state(data)
    finally:
        if service:
            service.close()
        engine.dispose()


if __name__ == "__main__":
    run()

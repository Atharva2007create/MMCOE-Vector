"""Private timing diagnostic only. Compare both new lanes to the recorded signatures."""

import os
from unittest.mock import patch

import full_confirmation as suite
from bounded_selection import Bounded, filtered_base
from excerpts import FILE, META, index
from local_archive import snapshot
from models import load_encoder, peak_rss_bytes
from native_view import NativeEnglish
from pilot import HERE, connect, integrity
from scorecard import load
from verify_bounded import signature

OUTPUT = HERE / "cpu-profile.json"


def parallel_translator():
    import ctranslate2

    factory = ctranslate2.Translator

    def build(*args, **kwargs):
        # Preserve model checks, tokenizer, precision, and decoding parameters.
        return factory(*args, **{**kwargs, "inter_threads": 2, "intra_threads": 1})

    with patch.object(ctranslate2, "Translator", build):
        return NativeEnglish()


def main():
    for key in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
        if os.environ.get(key) != "1":
            raise ValueError("Set CPU limits before process startup")
    if os.environ.get("OMP_WAIT_POLICY") != "PASSIVE":
        raise ValueError("OpenMP configuration")
    reference = load(HERE / "bounded-results.json")
    if reference["code"] != signature() or OUTPUT.exists():
        raise ValueError("Invalid or completed timing diagnostic")
    state = {"code": signature(), "runs": {}, "workers": 2, "intra_threads": 1, "wait": "PASSIVE"}
    engine = connect()
    service = None
    try:
        stamp = load(HERE / "selector-results.json")["snapshot"]
        if integrity(engine) != stamp or not FILE.exists() or not META.exists():
            raise ValueError("Original snapshot required")
        entries, matrix, mask = snapshot()
        encoder, _ = load_encoder("C")
        base = filtered_base(engine, entries, matrix, mask, encoder, index(entries, mask))
        service = Bounded(base, parallel_translator())
        with (
            patch.object(suite, "OUTPUT", OUTPUT),
            patch.object(suite, "RUNS", ("users-5a", "users-5b")),
        ):
            suite.reliability(engine, service, state)
            for k, run in state["runs"].items():
                # The original workload checks sequential parity if present. Bind the
                # standalone timing lanes to the original sequential control explicitly.
                control = reference["runs"]["sequential-1"]["cases"]
                run["signature_changes"] = [
                    a["id"]
                    for a, b in zip(run["cases"], control, strict=True)
                    if (a["id"], a["signature"]) != (b["id"], b["signature"])
                ]
            state["peak_bytes"] = peak_rss_bytes()
            state["snapshot_matches"] = integrity(engine) == stamp
            state["pool_after"] = engine.pool.checkedout()
            suite.save_state(state)
    finally:
        if service:
            service.close()
        engine.dispose()


if __name__ == "__main__":
    main()

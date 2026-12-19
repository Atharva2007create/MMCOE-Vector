"""Replay only exposed cases that encountered an execution error, preserving first attempts."""

import json
import sys
from hashlib import sha256

from app.knowledge.__main__ import connect
from audit import CHECKPOINT, ROOT

sys.path.insert(0, str(ROOT / "benchmarks/phase7-stage2"))
from run import (
    LOGGER,
    Capture,
    components,
    diagnostic_window,
    diagnostics,
    load_exposed,
)


def main():
    baseline = (CHECKPOINT / "exposed350.json").read_bytes()
    original = json.loads(baseline)
    if original["pending"]:
        raise ValueError("Wait for the full first-attempt run before replay")
    failed = {
        row["id"]
        for row in original["results"]
        if any(
            call["status"] == "service_unavailable"
            or any("category" in attempt for attempt in call["attempts"])
            for call in row["execution"]["retrieval"]
        )
    }
    if not failed:
        print("No infrastructure replays required", flush=True)
        return
    print("Isolated infrastructure replays:", sorted(failed), flush=True)
    engine = connect()
    handler = Capture()
    LOGGER.addHandler(handler)
    LOGGER.setLevel("INFO")
    try:
        components.evaluate(
            engine,
            [row for row in load_exposed() if row["id"] in failed],
            CHECKPOINT / "exposed-infrastructure-replay.json",
            original["dataset_sha256"],
            case_scope=diagnostics,
            diagnostic_window=diagnostic_window,
            run_id=sha256(baseline).hexdigest(),
        )
    finally:
        LOGGER.removeHandler(handler)
        engine.dispose()


if __name__ == "__main__":
    main()

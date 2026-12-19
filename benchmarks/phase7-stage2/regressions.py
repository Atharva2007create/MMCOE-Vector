"""Rerun the held Phase 2–4 regressions and the already-exposed 136-case Phase 7 subset."""

import json
import re
import sys

from app.chat.phase7_trace import (
    AnswerTrace,
    SearchTrace,
    evaluate,
    phase7_confirmation,
)
from app.core.settings import Settings
from app.ingestion.__main__ import save
from app.knowledge.__main__ import connect
from run import REPORTS, ROOT, code_fingerprint, diagnostics

sys.path.insert(0, str(ROOT / "benchmarks/phase7j"))
import protected


def focused(engine, output):
    accepted = {
        row["id"]: row
        for row in json.loads((REPORTS / "phase7stage1b-focused136.json").read_bytes())
    }
    fingerprint = code_fingerprint()
    current = {"run_id": fingerprint, "pending": sorted(accepted), "rows": []}
    if output.exists():
        current = json.loads(output.read_bytes())
        if current["run_id"] != fingerprint:
            raise ValueError(
                "Focused regression checkpoint differs from the current code"
            )
    legacy = ROOT / "benchmarks/phase7-remediation/confirmation/scenarios.jsonl"
    ids = b"|".join(re.escape(key.encode()) for key in accepted)
    known_id = re.compile(rb'"id"\s*:\s*"(?:' + ids + rb')"')
    service = AnswerTrace(SearchTrace(engine), Settings())
    with legacy.open("rb") as handle:
        for line in handle:
            if not known_id.search(line):
                continue
            case = json.loads(line)
            identifier = case["id"]
            if identifier not in current["pending"]:
                continue
            with diagnostics():
                observed = evaluate(case, service, engine)
                verdict = phase7_confirmation.score(case, observed, engine)
            current["rows"].append(
                {
                    "id": identifier,
                    "form": case["form"],
                    "kind": accepted[identifier]["kind"],
                    "status": observed["status"],
                    "checks": verdict["checks"],
                    "passed": verdict["passed"],
                    "failures": verdict["failure_checks"],
                }
            )
            current["pending"].remove(identifier)
            save(output, current)
    assert not current["pending"]
    print(
        "focused",
        sum(row["passed"] for row in current["rows"]),
        len(current["rows"]),
        flush=True,
    )


def main():
    checkpoint = ROOT / "benchmarks/phase7-stage2/checkpoints"
    fingerprint = code_fingerprint()
    path = checkpoint / "protected.json"
    if path.exists() and json.loads(path.read_bytes()).get("run_id") != fingerprint:
        raise ValueError(
            "Protected regression checkpoint differs from the current code"
        )
    if not path.exists() or "phase4" not in json.loads(path.read_bytes()):
        original_save = protected.save
        protected.save = lambda _, value: original_save(
            path, dict(value, run_id=fingerprint)
        )
        protected.main()
    engine = connect()
    try:
        focused(engine, checkpoint / "focused136.json")
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()

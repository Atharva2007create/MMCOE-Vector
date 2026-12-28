"""Paired exposed component replay. Keep queries and answer bodies local."""

import json
import sys
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "phase7h"))
import run_components as rc


def run():
    source = HERE.parents[1] / "data/reports"
    raw = (source / "phase7h-component-scenarios.json").read_bytes()
    old = json.loads((source / "phase7root-components350.json").read_bytes())
    assert sha256(raw).hexdigest() == old["dataset_sha256"]
    assert rc.Settings().intelligence_route == "baseline"
    target = HERE / "paired.json"
    out = []
    db = rc.connect()
    try:
        s = rc.ProductionTrace(rc.SearchTrace(db), rc.Settings())
        for row, p in zip(json.loads(raw), old["results"], strict=True):
            assert p["id"] == row["id"]
            if row["component"] == "documents":
                continue
            r = rc.evaluate_row(row, s, db)
            out.append(
                {
                    "id": row["id"],
                    "group": row["component"],
                    "before": p["passed"],
                    "after": r["passed"],
                    "failures": [k for k, v in r["checks"].items() if v is False],
                    "status": r.get("status"),
                }
            )
            if len(out) % 35 == 0:
                print(len(out), sum(x["after"] for x in out), flush=True)
                target.write_text(json.dumps(out, indent=2), encoding="utf8")
    finally:
        db.dispose()


if __name__ == "__main__":
    run()

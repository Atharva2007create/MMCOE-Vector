"""Separate deterministic navigation measurements, no override of strict or human results."""

import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).parent


def connected(trace, origin):
    # Must match the actual evidence ID of an emitted citation and a separately
    # checked collection record. A redirect to the same host is insufficient.
    expected = origin["version"]
    if trace["expected"] != [expected]:
        raise ValueError("edition changed")
    targets = {
        a["destination"]
        for a in origin["aliases"]
        if a["same_title"] and a["same_year"] and a["same_text"]
    }
    return any(
        d in targets
        and expected in old
        and any(d in vs and h == chunk for vs, h in trace["citations"])
        for d, chunk, old in trace["audit"].get("locations", [])
    )


def load(name):
    return json.loads((ROOT / (name + ".json")).read_bytes())["cases"]


def rows(label):
    records = [
        json.loads(line)
        for line in (ROOT / (label + ".jsonl")).read_bytes().splitlines()
    ]
    assert len(records) == 280
    return {r["id"]: r for r in records}


def main():
    archive, review = load("origin-audit"), load("lineage-revised")
    base, trial, current = map(rows, ["precise", "contextual", "lineage"])
    assert base.keys() == trial.keys() == current.keys()
    counts = Counter()
    cases = {}
    for k, r in current.items():
        for f in (
            "question",
            "expected",
            "checks",
            "status",
            "citations",
            "claims",
            "retained",
        ):
            assert base[k][f] == trial[k][f] == r[f], (k, f)
        if k not in archive:
            continue
        o = archive[k]
        verdict = review[k]
        assert verdict["semantic"] == "pending"
        exact = verdict["task"] in ("among alternatives", "single destination")
        equivalent = (
            not exact
            and verdict["task"] == "redirect for review"
            and verdict["quote"] == "all quotations linked"
            and connected(r, o)
        )
        row = {
            "exact": exact,
            "same_archive_location": equivalent,
            "strict": r["passed"],
            "targeted_clarification": bool(r["audit"].get("missing_scope")),
        }
        cases[k] = row
        counts.update(row)
    assert len(cases) == 70
    print(counts)
    with (ROOT / "lineage-locations.json").open("x") as f:
        json.dump({"counts": counts, "cases": cases}, f, indent=2)


if __name__ == "__main__":
    main()

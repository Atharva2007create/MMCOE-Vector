"""Aggregate local, blinded reviewer decisions with no automatic credit."""

import csv
import json
import sys
from collections import Counter
from pathlib import Path

FIELDS = (
    "intent_fit",
    "claim_support",
    "scope_year",
    "completeness",
    "privacy",
    "language",
)


def ballot(path, keys):
    decisions = {}
    with Path(path).open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            k = row["review_key"]
            if k not in keys or k in decisions:
                raise ValueError("Unknown or duplicate review key")
            marks = tuple(row[field].strip().lower() for field in FIELDS)
            if not set(marks) <= {"pass", "fail", "unresolved", ""}:
                raise ValueError("Invalid mark")
            decisions[k] = marks
    return decisions


def adjudicate(a, b, third=None):
    if not a or not b:
        return "pending"
    marks = []
    for i, (left, right) in enumerate(zip(a, b, strict=True)):
        if not left or not right:
            return "pending"
        if left == right:
            marks.append(left)
        else:
            marks.append(third[i] if third else "unresolved")
    if "fail" in marks:
        return "fail"
    return (
        "pass"
        if len(marks) == len(FIELDS) and all(v == "pass" for v in marks)
        else "unresolved"
    )


def aggregate(paths, label="evidence"):
    if label not in {"evidence", "lineage", "guide", "reader", "section4"}:
        raise ValueError("unknown review population")
    if len(paths) not in (2, 3) or len({Path(p).resolve() for p in paths}) != len(
        paths
    ):
        raise ValueError(
            "Supply two distinct independent review sheets and optionally a third adjudication sheet"
        )
    data = json.loads(Path(__file__).with_name(f"{label}-revised.json").read_bytes())
    keys = [v["review_key"] for v in data["cases"].values() if "review_key" in v]
    if len(keys) != 70:
        raise ValueError("Unexpected review population")
    votes = [ballot(path, keys) for path in paths]
    decisions = {k: adjudicate(*(v.get(k) for v in votes)) for k in set(keys)}
    return {
        "distinct": Counter(decisions.values()),
        "panel": Counter(decisions[k] for k in keys),
    }


if __name__ == "__main__":
    populations = {
        "--lineage": "lineage",
        "--guide": "guide",
        "--reader": "reader",
        "--section4": "section4",
    }
    label = populations.get(sys.argv[1] if len(sys.argv) > 1 else "", "evidence")
    print(aggregate(sys.argv[1:] if label == "evidence" else sys.argv[2:], label))

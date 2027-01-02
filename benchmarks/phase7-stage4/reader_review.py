"""Cross-check the original failures with the archive audit, after replay only."""

import json
from collections import Counter

from guide_checks import changes
from location_check import ROOT, connected, load, rows


def main():
    before, after = map(rows, ("guide", "reader"))
    delta = changes(before, after)
    registry = load("reader-registry")
    origin = load("reader-origin")
    review = load("reader-revised")
    failures = {}
    counts = Counter()
    for i, r in registry.items():
        a, b = before[i], after[i]
        o = origin[i]
        assert (
            a["expected"] == [o["version"]]
            and r["review"] == o["review"]
            and r["official"]
            and r["extracted"]
        )
        assert review[i]["semantic"] == "pending"
        linked = review[i]["quote"] == "all quotations linked"
        assert linked == bool(b["citations"])
        exact = b["checks"]["supporting_source"]
        alias = linked and not exact and connected(b, o)
        counts["linked"] += linked
        counts["exact"] += exact
        counts["equivalent"] += alias
        if a["passed"]:
            continue
        reason = (
            "recovered"
            if b["passed"]
            else "screened"
            if not r["literal_safe"]
            else "redirect"
            if r["relation"] == "destination only"
            else "version or scope"
            if not exact
            else "absent from pool"
            if not b["literal_in_pool"]
            else "in pool omitted"
        )
        failures[i] = {
            "result": reason,
            "expected": o["version"],
            "review": o["review"],
            "label_collision": r["label_collision"],
            "literal_in_question": r["literal_in_question"],
            "alternative": alias,
            "original_status_met": b["checks"]["status"],
            "route": b["audit"]["reason"],
        }
    assert len(registry) == 70
    groups = Counter(x["result"] for x in failures.values())
    result = {
        "changes": delta,
        "archive_counts": counts,
        "groups": groups,
        "opening_misses": failures,
    }
    print(
        counts,
        groups,
        "literal specified",
        [i for i, x in failures.items() if x["literal_in_question"]],
    )
    with (ROOT / "reader-deltas.json").open("x") as f:
        json.dump(result, f, indent=2)


if __name__ == "__main__":
    main()

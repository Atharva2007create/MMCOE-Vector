"""Join local blind ballots without changing frozen literal checks or publishing text."""

import json
import sys
from collections import Counter
from secrets import SystemRandom

from replay import HERE
from review_votes import FIELDS, adjudicate, ballot

LOCAL = HERE.parents[1] / "data/reports/grounded-final-review"


def reviewed(rows, first, second, third):
    out = {}
    for i, r in rows.items():
        k = r["review_key"]
        a, b = first[k], second[k]
        c = third.get(k)
        result = adjudicate(a, b, c)
        if not result or result == "pending":
            raise ValueError("incomplete votes")
        marks = {
            field: (l if l == rmark else c[j])
            for j, (field, l, rmark) in enumerate(zip(FIELDS, a, b, strict=True))
        }
        if not all(marks.values()):
            raise ValueError("incomplete adjudication")
        out[i] = {"overall": result, **marks}
    return out


def main(prepare):
    rows = json.loads((HERE / "grounded-final.json").read_bytes())["cases"]
    keys = {r["review_key"] for r in rows.values()}
    first, second = (ballot(LOCAL / f"{tag}.csv", keys) for tag in ("a", "b"))
    assert first.keys() == second.keys() == keys and all(
        all(v) for v in [*first.values(), *second.values()]
    )
    disputes = {k for k in keys if first[k] != second[k]}
    if prepare:
        packet = [
            r
            for r in map(json.loads, (LOCAL / "a.jsonl").read_bytes().splitlines())
            if r["review_key"] in disputes
        ]
        assert len(packet) == len(disputes)
        SystemRandom().shuffle(packet)
        with (LOCAL / "tie.jsonl").open("x", encoding="utf8") as f:
            for n, row in enumerate(packet, 1):
                print(json.dumps({**row, "n": n}, ensure_ascii=False), file=f)
        print("Disputed distinct answers", len(disputes))
        return
    third = ballot(LOCAL / "c.csv", disputes) if disputes else {}
    assert third.keys() == disputes and all(all(v) for v in third.values())
    out = reviewed(rows, first, second, third)
    by_key = {rows[i]["review_key"]: v for i, v in out.items()}
    for population in (out, by_key):
        print(
            len(population),
            {
                field: dict(Counter(x[field] for x in population.values()))
                for field in ("overall", *FIELDS)
            },
        )
    for flag in (True, False):
        print(
            "Strict",
            flag,
            Counter(v["overall"] for i, v in out.items() if rows[i]["passed"] == flag),
        )
    with (HERE / "grounded-ai.json").open("x") as f:
        json.dump(
            {"distinct": len(keys), "disputed": len(disputes), "ai_review": out},
            f,
            indent=2,
        )
        print(file=f)


if __name__ == "__main__":
    main(sys.argv[1:] == ["--prepare"])

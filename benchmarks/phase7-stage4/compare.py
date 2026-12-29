"""Paired strict results and redacted trace index. Does not run retrieval or change labels."""

import csv
import json
from collections import Counter, defaultdict
from statistics import quantiles

from paired import HERE, rc
from replay import key
from sqlalchemy import text


def read(name):
    return [
        json.loads(line) for line in (HERE / f"{name}.jsonl").read_bytes().splitlines()
    ]


def cause(r):
    if r["passed"]:
        return "pass"
    if not r["id"].startswith("grounding"):
        return "+".join(r["failed"])
    if r["status"] == "out_of_scope":
        return "scope"
    if r["status"] == "service_unavailable":
        return "service"
    if not r["matched"]:
        return "version absent"
    if "supporting_source" in r["failed"]:
        return (
            "not cited, literal in pool"
            if r["literal_in_pool"]
            else "not cited, no literal"
        )
    if "claim" in r["failed"]:
        return (
            "literal in pool, omitted"
            if r["literal_in_pool"]
            else "source cited, no literal in pool"
        )
    return "+".join(r["failed"])


def summarise(rows):
    result = {}
    for group in ("intent", "parameters", "grounding", "behaviour"):
        part = [r for r in rows if r["id"].startswith(group + "-")]
        assert len(part) == 70
        result[group] = {
            "passed": sum(r["passed"] for r in part),
            "gains": [r["id"] for r in part if not r["before"] and r["passed"]],
            "losses": [r["id"] for r in part if r["before"] and not r["passed"]],
            "failures": dict(Counter(cause(r) for r in part if not r["passed"])),
            "checks": {
                k: [sum(v), len(v)]
                for k in sorted(set().union(*(r["checks"] for r in part)))
                if (
                    v := [
                        r["checks"][k] for r in part if r["checks"].get(k) is not None
                    ]
                )
            },
        }
    for group in ("grounding", "all_answers"):
        part = [
            r
            for r in rows
            if r["ms"] is not None
            and (group == "all_answers" or r["id"].startswith(group))
        ]
        result[group + "_p95_ms"] = {
            k: round(quantiles([r[k] for r in part], n=20, method="inclusive")[-1], 2)
            for k in ("ms", "search_ms")
        }
    return result


def run():
    names = ["control", "trial", "section"]
    runs = {n: read(n) for n in names}
    original = json.loads((HERE / "paired.json").read_bytes())
    fixture = json.loads(
        (HERE.parents[1] / "data/reports/phase7h-component-scenarios.json").read_bytes()
    )
    q = {x["id"]: x for x in fixture}
    for rows in runs.values():
        assert [x["id"] for x in original] == [x["id"] for x in rows]
    assert all(x["passed"] == x["before"] for x in runs["control"])
    # Public citation DTO omits the source version. Resolve only unambiguous
    # active mappings within the observed pool for the early control trace.
    versions = defaultdict(set)
    db = rc.connect()
    with db.connect() as conn:
        assert conn.scalar(text("show statement_timeout")) == "2s"
        for rid, vid in conn.execute(
            text("""SELECT e.chunk_id,e.version_id FROM kb_evidence e JOIN kb_version v ON v.id=e.version_id WHERE e.active AND v.active AND e.chunk_id IS NOT NULL
        UNION ALL SELECT f.id,e.version_id FROM kb_fact f JOIN kb_evidence e ON e.id=f.evidence_id JOIN kb_version v ON v.id=e.version_id WHERE e.active AND v.active AND f.active""")
        ):
            versions[key(rid)].add(key(vid))
        status = {
            key(i): s
            for i, s in conn.execute(
                text("select id,review_status from kb_version where active")
            )
        }
    db.dispose()
    result = {n: summarise(rows) for n, rows in runs.items()}
    result["grounding_parent_status"] = dict(
        Counter(
            status.get(r["expected"][0], "inactive")
            for r in runs["control"]
            if r["id"].startswith("grounding")
        )
    )
    with (HERE / "comparison.csv").open("x", newline="", encoding="utf8") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "case",
                "question_hash",
                "control",
                "trial",
                "section",
                "control_version_candidates",
                "section_status",
                "section_strict_claim",
                "manual_review",
            ]
        )
        for a, b, c in zip(*runs.values(), strict=True):
            linked = {
                v for _, eid in a["citations"] for v in versions[eid] if v in a["pool"]
            }
            review = [
                name
                for name, r in zip(names, [a, b, c], strict=True)
                if r["checks"].get("supporting_source")
                and r["checks"].get("claim") is False
            ]
            w.writerow(
                [
                    a["id"],
                    key(q[a["id"]]["query"]),
                    cause(a),
                    cause(b),
                    cause(c),
                    " ".join(sorted(linked)),
                    c["status"],
                    c["checks"].get("claim"),
                    " ".join(review),
                ]
            )
    with (HERE / "comparison.json").open("x") as f:
        json.dump(result, f, indent=2)


if __name__ == "__main__":
    run()

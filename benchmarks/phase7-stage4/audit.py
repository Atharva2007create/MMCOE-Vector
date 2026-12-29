"""Redacted post-scoring audit. This module is never used for selection."""

import csv
import json
from collections import Counter, defaultdict
from hashlib import sha256

from app.chat.query import Context, plan_query, safe_context
from compare import read, summarise
from replay import HERE, key, rc
from sqlalchemy import text


def audit():
    src = HERE.parents[1] / "data/reports"
    raw = (src / "phase7h-component-scenarios.json").read_bytes()
    assert (
        sha256(raw).hexdigest()
        == json.loads((src / "phase7root-components350.json").read_bytes())[
            "dataset_sha256"
        ]
    )
    questions = {q["id"]: q for q in json.loads(raw)}
    versions = defaultdict(set)
    for q in questions.values():
        if q["component"] == "grounding":
            versions[q["query"]].add(q["expect"]["evidence"][0]["version_id"])
    old = read("section")
    runs = {
        name: read(name)
        for name in ("locator", "revision", "bounded", "frozen", "scoped")
    }
    summary = {}
    for name, rows in runs.items():
        assert len(rows) == len(old) == 280
        assert all(
            x["id"] == y["id"] and x["question"] == y["question"]
            for x, y in zip(old, rows, strict=True)
        )
        summary[name] = summarise(
            [{**r, "before": o["passed"]} for o, r in zip(old, rows, strict=True)]
        )
    db = rc.connect()
    with db.connect() as c:
        status = {
            key(v): s
            for v, s in c.execute(
                text("SELECT id, review_status FROM kb_version WHERE active")
            )
        }
    db.dispose()
    audit_rows = []
    for a, r in zip(old, runs["scoped"], strict=True):
        q = questions[r["id"]]
        assert key(q["query"]) == r["question"]
        reason = r.get("audit", {}).get("reason", "planner")
        checks = r["checks"]
        manual = False
        expected = r["expected"]
        if q["component"] == "grounding":
            assert len(expected) == 1 and expected[0] in status
            if checks["supporting_source"]:
                if not checks["claim"]:
                    reason = (
                        "clause omitted"
                        if r["literal_in_pool"]
                        else "literal absent in eligible rows"
                    )
                    manual = True
                else:
                    reason = "pass"
            elif reason == "baseline":
                reason = r["status"]
        if q["component"] == "parameters" and "parameters" in r["failed"]:
            planned = plan_query(q["query"], Context()).context
            assert all(
                getattr(planned.parameters, k) == v
                for k, v in q["expect"]["parameters"].items()
            )
            assert (
                planned.parameters.seat
                and not safe_context(planned).parameters.seat
                and "seat" not in r["retained"]
            )
            reason = "seat suppressed in retained context"
        if q["component"] == "intent":
            reason = "pass" if r["passed"] else "intent"
        cites = [v for vs, _ in r["citations"] for v in vs]
        assert all(v in status for v in cites)
        if r.get("audit", {}).get("reason") == "archive":
            assert (
                cites
                and set(cites) == {r["audit"]["selected"]}
                and checks["citation_references"]
            )

        def state(vs):
            return " ".join(f"{v}/{status.get(v, 'unknown')}" for v in sorted(set(vs)))

        audit_rows.append(
            {
                "case": r["id"],
                "question_hash": r["question"],
                "opening": a["passed"],
                "opening_pool_includes_expected": bool(a["matched"]),
                "opening_literal_in_pool": a["literal_in_pool"],
                "opening_strict_claim": a["checks"].get("claim"),
                "selection": r.get("audit", {}).get("reason", "planner"),
                "selected_version": r.get("audit", {}).get("selected"),
                "literal_in_pool": r["literal_in_pool"],
                "clause_hashes": " ".join(r.get("audit", {}).get("clauses", [])),
                "claim_hashes": " ".join(c[0] for c in r["claims"]),
                "evidence_hashes": " ".join(c[1] for c in r["citations"]),
                "final": r["passed"],
                "opening_failures": " ".join(a["failed"]),
                "failures": " ".join(r["failed"]),
                "status": r["status"],
                "reason": reason,
                "intents": " ".join(r["intents"] or []),
                "parsed": " ".join(r["slots"]),
                "retained": " ".join(r["retained"]),
                "expected": state(expected),
                "opening_cited": state([v for vs, _ in a["citations"] for v in vs]),
                "cited": state(cites),
                "distinct_labels_same_prompt": len(versions[q["query"]])
                if q["component"] == "grounding"
                else None,
                "literal_in_prompt": rc.fold(q["expect"]["claim"])
                in rc.fold(q["query"])
                if "claim" in q["expect"]
                else None,
                "strict_claim": checks.get("claim"),
                "review": manual,
            }
        )
    with (HERE / "scoped-audit.csv").open("x", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, fieldnames=list(audit_rows[0]))
        w.writeheader()
        w.writerows(audit_rows)
    with (HERE / "scoped-audit.json").open("x") as f:
        json.dump(summary, f, indent=2)
    print(Counter(r["reason"] for r in audit_rows if not r["final"]))
    print(
        "Multiple labels",
        [
            (r["case"], r["distinct_labels_same_prompt"])
            for r in audit_rows
            if (r["distinct_labels_same_prompt"] or 0) > 1
        ],
    )
    print(
        "literal also in prompt",
        sum(bool(r["literal_in_prompt"]) for r in audit_rows if r["review"]),
    )


if __name__ == "__main__":
    audit()

"""Post-run paired scoring and archived provenance audit. No selection inputs."""

import json
from collections import Counter

from compare import read, summarise
from locator import EVIDENCE_JOIN, official_url
from replay import HERE, key, rc
from sqlalchemy import text


def main(previous="scoped", label="clauses"):
    prior = read(previous)
    current = read(label)
    assert len(current) == 280
    paired = []
    for a, b in zip(prior, current, strict=True):
        assert (a["id"], a["question"], a["expected"]) == (
            b["id"],
            b["question"],
            b["expected"],
        )
        paired.append({**b, "before": a["passed"]})
    summary = summarise(paired)
    summary["lost_checks"] = [
        [a["id"], k]
        for a, b in zip(prior, current, strict=True)
        for k, v in a["checks"].items()
        if v and not b["checks"].get(k)
    ]
    db = rc.connect()
    try:
        with db.connect() as c:
            versions = {
                key(v): s
                for v, s in c.execute(
                    text("SELECT id, review_status FROM kb_version WHERE active")
                )
            }
            sql = text(f"""SELECT c.id,v.id,r.source_id,r.url,v.final_url FROM kb_evidence e
            JOIN kb_chunk c ON c.id=e.chunk_id {EVIDENCE_JOIN}
            WHERE c.active AND e.active AND v.active AND r.source_id IN ('MMCOE','MAHA_CET')""")
            eligible = {
                (key(chunk), key(version))
                for chunk, version, source, url, final in c.execute(sql)
                if official_url(url, source)
                and (not final or official_url(final, source))
            }
    finally:
        db.dispose()
    cases = {}
    for b in paired:
        if not b["id"].startswith("grounding"):
            continue
        status = versions[b["expected"][0]]
        route = b["audit"]["reason"]
        unresolved = [
            h for vs, h in b["citations"] if not any((h, v) in eligible for v in vs)
        ]
        reason = route
        if b["passed"]:
            reason = "literal pass"
        elif b["checks"]["supporting_source"]:
            reason = (
                "literal omitted"
                if b["literal_in_pool"]
                else "literal absent from safe pool"
            )
        elif route == "baseline":
            reason = b["status"]
        cases[b["id"]] = {
            "review": status,
            "route": route,
            "result": reason,
            "unconfirmed_links": unresolved,
        }
    summary["reasons"] = Counter(v["result"] for v in cases.values())
    summary["reviews"] = Counter(v["review"] for v in cases.values())
    summary["cases"] = cases
    print(
        summary["reasons"],
        summary["reviews"],
        [k for k, v in cases.items() if v["unconfirmed_links"]],
    )
    with (HERE / f"{label}-audit.json").open("x") as f:
        json.dump(summary, f, indent=2)


if __name__ == "__main__":
    main()

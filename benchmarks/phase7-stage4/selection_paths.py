"""Compare private selectors on immutable IDs. Never persist query text or source bodies."""

import json
from collections import Counter

from archive_registry import INJECTION, PRIVATE, fixture, restricted_passage
from compare import read
from replay import HERE, key, rc
from sqlalchemy import text

LABELS = ("evidence", "publication", "precise")
LOCATIONS = text("""SELECT e.page,e.table_no,e.row_no,e.section,c.body,r.url
FROM kb_evidence e JOIN kb_chunk c ON c.id=e.chunk_id JOIN kb_version v ON v.id=e.version_id
JOIN kb_resource r ON r.id=v.resource_id
WHERE v.active AND e.active AND c.active AND e.version_id=:version
ORDER BY e.page,e.table_no,e.row_no,e.id LIMIT 2049""")


def evidence_location(conn, q, source):
    version = q["expect"]["evidence"][0]["version_id"]
    rows = conn.execute(LOCATIONS, {"version": version}).all()
    assert 0 < len(rows) <= 2048
    literal = rc.fold(q["expect"]["claim"])
    eligible = []
    headings = False
    for i, r in enumerate(rows, 1):
        if literal not in rc.fold(r.body):
            continue
        if r.section and literal in rc.fold(r.section):
            headings = True
        if (
            restricted_passage(r.body, r.url)
            or PRIVATE.search(r.body)
            or INJECTION.search(r.body)
        ):
            continue
        eligible.append(
            {"ordinal": i, "page": r.page, "table": r.table_no, "row": r.row_no}
        )
    assert bool(eligible) == source["literal_safe"]
    return {
        "rows": len(rows),
        "literal_in_heading": headings,
        "first_screened": eligible[0] if eligible else None,
        "screened_matches": len(eligible),
    }


def first(r, s):
    if r["passed"]:
        return "strict pass"
    a = r["audit"]
    if s["label_collision"]:
        return "conflicting labels"
    if a.get("edition_guard"):
        return a["edition_guard"]
    if a["reason"] in ("ambiguous", "scope"):
        return a["reason"]
    if r["status"] == "out_of_scope":
        return "scope"
    if not s["literal_safe"]:
        return "no eligible match"
    if s["relation"] == "other":
        return "different edition"
    if s["relation"] == "destination only":
        return "redirect only"
    if not r["literal_in_pool"]:
        return "clause absent from pool"
    if r["checks"]["claim"] is False:
        return "clause not in answer"
    if r["checks"]["supporting_source"] is False:
        return "citation"
    return "status"


def positions(r):
    (v,) = r["expected"]
    return {
        "pool": r["pool"].index(v) + 1 if v in r["pool"] else None,
        "citation": next(
            (i for i, (vs, _) in enumerate(r["citations"], 1) if v in vs), None
        ),
        "pool_size": len(r["pool"]),
        "literal_in_pool": r["literal_in_pool"],
        "status": r["status"],
        "failed": r["failed"],
    }


def main():
    runs = [{r["id"]: r for r in read(label)} for label in LABELS]
    assert all(len(run) == 280 and run.keys() == runs[0].keys() for run in runs)
    delta = {}
    for name, before, after in zip(LABELS[1:], runs[:-1], runs[1:], strict=True):
        changes = {
            k: []
            for k in [
                "gains",
                "losses",
                "claim_changes",
                "citation_changes",
                "status_changes",
                "pool_changes",
                "check_changes",
            ]
        }
        for case, a in before.items():
            b = after[case]
            assert (a["question"], a["expected"]) == (b["question"], b["expected"])
            if a["passed"] != b["passed"]:
                changes["gains" if b["passed"] else "losses"].append(case)
            for k, field in zip(
                ["claim", "citation", "status", "pool", "check"],
                ["claims", "citations", "status", "pool", "checks"],
                strict=True,
            ):
                if a[field] != b[field]:
                    changes[k + "_changes"].append(case)
        delta[name] = changes
    sources = json.loads((HERE / "precise-registry.json").read_bytes())["cases"]
    cases = {}
    engine = rc.connect()
    try:
        with engine.connect() as conn:
            assert conn.scalar(text("show statement_timeout")) == "2s"
            for q in fixture():
                if q["component"] != "grounding":
                    continue
                k = q["id"]
                r = runs[-1][k]
                s = sources[k]
                assert r["expected"] == [key(q["expect"]["evidence"][0]["version_id"])]
                cases[k] = {
                    "version": r["expected"][0],
                    "review": s["review"],
                    "first": first(r, s),
                    "relation": s["relation"],
                    "raw": s["raw"],
                    "collision": s["label_collision"],
                    "location": evidence_location(conn, q, s),
                    "stages": {
                        label: positions(run[k])
                        for label, run in zip(LABELS, runs, strict=True)
                    },
                }
    finally:
        engine.dispose()
    assert len(cases) == 70
    totals = Counter(x["first"] for x in cases.values())
    print(totals, delta)
    with (HERE / "precise-paths.json").open("x") as out:
        json.dump({"deltas": delta, "counts": totals, "cases": cases}, out, indent=2)


if __name__ == "__main__":
    main()

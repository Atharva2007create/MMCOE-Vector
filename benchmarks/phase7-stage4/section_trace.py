"""Join frozen ranks to active archived locators. Persist only redacted provenance."""

import json
from collections import defaultdict

from archive_registry import fixture
from compare import read
from navigator import safe
from replay import HERE, key, rc
from sqlalchemy import text


def main():
    run = {r["id"]: r for r in read("section4")}
    records = json.loads((HERE / "section4-revised.json").read_bytes())["cases"]
    cases = {
        q["id"]: q
        for q in fixture()
        if q["id"] in records and "opening_cause" in records[q["id"]]
    }
    assert len(cases) == 32
    versions = defaultdict(list)
    db = rc.connect()
    try:
        with db.connect() as c:
            raw = c.execute(
                text("""SELECT e.version_id,e.page,e.section,e.table_no,e.row_no,
                 c.id,c.body,r.url FROM kb_evidence e JOIN kb_version v ON v.id=e.version_id
                 JOIN kb_resource r ON r.id=v.resource_id JOIN kb_chunk c ON c.id=e.chunk_id
                 WHERE e.active AND v.active AND c.active AND e.version_id=ANY(:ids)
                 ORDER BY e.page,e.table_no,e.row_no,e.id LIMIT 4097"""),
                {
                    "ids": list(
                        {
                            q["expect"]["evidence"][0]["version_id"]
                            for q in cases.values()
                        }
                    )
                },
            ).all()
            if len(raw) > 4096:
                raise ValueError("Audit bound exceeded")
            for row in raw:
                versions[key(row.version_id)].append(row)
        results = {}
        for i, q in cases.items():
            r = records[i]
            version = r["version"]
            keyword = rc.fold(q["expect"]["claim"])
            found = []
            selected = defaultdict(list)
            for label, (v, ch) in enumerate(run[i]["citations"], 1):
                if version in v:
                    selected[ch].append("S" + str(label))
            for row in versions[version]:
                if not safe(row.body, row.url):
                    continue
                pos = rc.fold(row.body).find(keyword)
                if pos >= 0:
                    found.append(
                        {
                            "section_hash": key(row.section) if row.section else None,
                            "page": row.page,
                            "table": row.table_no,
                            "row": row.row_no,
                            "chunk_hash": key(row.id),
                            "normalized_span": [pos, pos + len(keyword)],
                            "matching_chunk_citations": selected.get(key(row.id), []),
                        }
                    )
            results[i] = {
                "expected_version": version,
                "selected_versions": sorted(
                    {h for vs, _ in run[i]["citations"] for h in vs}
                ),
                "first_failure": r["opening_cause"],
                "literal_in_question": keyword in rc.fold(q["query"]),
                "eligible_span_count": len(found),
                "sample_screened_locations": found[:4],
                "selected_references": r["support"],
                "quoted_spans": r["source_trace"],
                "literal_rank": r["ranks"],
            }
        with (HERE / "section4-traces.json").open("x") as f:
            json.dump(results, f, indent=2)
        print(len(raw), len(results))
    finally:
        db.dispose()


if __name__ == "__main__":
    main()

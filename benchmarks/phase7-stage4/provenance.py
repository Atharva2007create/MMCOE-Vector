"""Local provenance and benchmark audit. Never used by retrieval."""

import json
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path

from locator import EVIDENCE_JOIN, INJECTION, PRIVATE, official_url, restricted_passage
from replay import HERE, key, rc
from sqlalchemy import text


def audit():
    root = HERE.parents[1]
    src = root / "data/reports"
    raw = (src / "phase7h-component-scenarios.json").read_bytes()
    assert (
        sha256(raw).hexdigest()
        == json.loads((src / "phase7root-components350.json").read_bytes())[
            "dataset_sha256"
        ]
    )
    groups = defaultdict(set)
    results = {}
    db = rc.connect()
    with db.connect() as conn:
        for r in json.loads(raw):
            if r["component"] != "grounding":
                continue
            version = r["expect"]["evidence"][0]["version_id"]
            groups[key(r["query"])].add(version)
            claim = rc.fold(r["expect"]["claim"])
            rows = conn.execute(
                text(
                    f"""SELECT v.raw_path,v.extracted_path,v.extracted_hash,v.review_status,r.url,r.source_id,v.final_url,c.body FROM kb_evidence e JOIN kb_chunk c ON e.chunk_id=c.id {EVIDENCE_JOIN} WHERE v.id=:v AND v.active AND e.active AND c.active"""
                ),
                {"v": version},
            ).all()
            x = rows[0]

            def check(path, digest):
                if not path:
                    return False
                p = (root / path).resolve()
                return (
                    p.is_relative_to((root / "data").resolve())
                    and p.is_file()
                    and sha256(p.read_bytes()).hexdigest() == digest
                )

            matches = [t for t in rows if claim in rc.fold(t.body)]
            results[r["id"]] = {
                "prompt": key(r["query"]),
                "version": key(version),
                "review": x.review_status,
                "official": official_url(x.url, x.source_id)
                and (not x.final_url or official_url(x.final_url, x.source_id)),
                "raw": check(x.raw_path, Path(x.raw_path).stem if x.raw_path else ""),
                "extracted": check(x.extracted_path, x.extracted_hash),
                "literal": bool(matches),
                "safe_match": any(
                    not (
                        restricted_passage(t.body, x.url)
                        or PRIVATE.search(t.body)
                        or INJECTION.search(t.body)
                    )
                    for t in matches
                ),
                "literal_requested": claim in rc.fold(r["query"]),
            }
    db.dispose()
    assert len(results) == 70
    for v in results.values():
        v["conflicting_labels"] = len(groups[v["prompt"]]) > 1
    print(Counter(k for v in results.values() for k, x in v.items() if x is True))
    for k in ["safe_match", "raw", "extracted", "official", "conflicting_labels"]:
        print(
            k,
            [i[-2:] for i, v in results.items() if v[k] == (k == "conflicting_labels")],
        )
    with (HERE / "provenance.json").open("x") as f:
        json.dump(results, f, indent=2)


if __name__ == "__main__":
    audit()

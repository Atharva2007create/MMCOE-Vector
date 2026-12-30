"""Read-only version registry and independent archive diagnostics. No label mutations."""

import json
from collections import Counter, defaultdict
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path

from locator import (
    EVIDENCE_JOIN,
    INJECTION,
    PRIVATE,
    official_url,
    restricted_passage,
    title_key,
)
from paired import HERE, rc
from replay import key
from sqlalchemy import text

ROOT = HERE.parents[1]


def fixture():
    src = ROOT / "data/reports"
    raw = (src / "phase7h-component-scenarios.json").read_bytes()
    assert (
        sha256(raw).hexdigest()
        == json.loads((src / "phase7root-components350.json").read_bytes())[
            "dataset_sha256"
        ]
    )
    return json.loads(raw)


def valid_file(path, digest):
    if not path or not digest:
        return False
    p = (ROOT / path).resolve()
    if not p.is_relative_to((ROOT / "data").resolve()) or not p.is_file():
        return False
    with p.open("rb") as f:
        h = sha256()
        for block in iter(lambda: f.read(262144), b""):
            h.update(block)
        return h.hexdigest() == digest


@dataclass(frozen=True)
class Source:
    version: str
    authority: str
    url: str
    final: str
    title: str
    year: str | None
    status: str
    extraction: str
    raw_ok: bool
    text_ok: bool

    @property
    def official(self):
        return bool(
            official_url(self.url, self.authority)
            and self.final
            and official_url(self.final, self.authority)
        )

    def relation(self, other):
        if not (
            self.official
            and other.official
            and self.text_ok
            and other.text_ok
            and self.authority == other.authority
            and other.final == other.url
        ):
            return "unresolved"
        if self.version == other.version and self.url == other.url:
            return "exact"
        if self.final != other.url:
            return "different"
        if (
            self.year == other.year
            and self.raw_ok
            and other.raw_ok
            and self.extraction == other.extraction
            and title_key(self.title) == title_key(other.title)
        ):
            return "same archived content"
        return "destination only"


def load_registry(conn, versions):
    rows = conn.execute(
        text("""SELECT v.id,r.source_id,r.url,v.final_url,v.title,v.academic_year,
    v.review_status,v.extracted_hash,v.raw_path,v.extracted_path
    FROM kb_version v JOIN kb_resource r ON r.id=v.resource_id
    WHERE v.active AND v.review_status IN ('VERIFIED','PARTIALLY_VERIFIED','UNVERIFIED')""")
    )
    sources = {}
    for r in rows:
        k = key(r.id)
        if k not in versions:
            continue
        if k in sources:
            raise ValueError("ambiguous archive identifier")
        sources[k] = Source(
            *r[:8],
            valid_file(r.raw_path, Path(r.raw_path).stem if r.raw_path else None),
            valid_file(r.extracted_path, r.extracted_hash),
        )
    if versions != set(sources):
        raise ValueError("unknown or inactive version")
    return sources


def audit(label):
    from compare import read

    questions = [r for r in fixture() if r["component"] == "grounding"]
    runs = {r["id"]: r for r in read(label) if r["id"].startswith("grounding-")}
    assert len(questions) == len(runs) == 70
    ids = {v for r in runs.values() for v in r["expected"]}
    ids.update(
        v for r in runs.values() for versions, _ in r["citations"] for v in versions
    )
    db = rc.connect()
    groups = defaultdict(set)
    cases = {}
    try:
        with db.connect() as conn:
            registry = load_registry(conn, ids)
            for q in questions:
                r = runs[q["id"]]
                exp = q["expect"]
                assert r["question"] == key(q["query"])
                assert r["expected"] == [key(exp["evidence"][0]["version_id"])]
                s = registry[r["expected"][0]]
                assert s.url == exp["evidence"][0]["url"]
                groups[r["question"]].add(s.version)
                rows = conn.execute(
                    text(f"""SELECT c.body FROM kb_evidence e JOIN kb_chunk c ON c.id=e.chunk_id {EVIDENCE_JOIN}
                 WHERE e.version_id=:v AND v.active AND e.active AND c.active LIMIT 2049"""),
                    {"v": s.version},
                ).all()
                assert 0 < len(rows) <= 2048
                literal = rc.fold(exp["claim"])

                def disclosable(body, url=s.url):
                    return not (
                        restricted_passage(body, url)
                        or PRIVATE.search(body)
                        or INJECTION.search(body)
                    )

                visible = [t for (t,) in rows if disclosable(t)]
                targets = {v for versions, _ in r["citations"] for v in versions}
                links = {s.relation(registry[v]) for v in targets}
                relation = next(
                    (
                        x
                        for x in ["exact", "same archived content", "destination only"]
                        if x in links
                    ),
                    "other" if targets else "none",
                )
                cases[r["id"]] = {
                    "relation": relation,
                    "review": s.status,
                    "official": s.official,
                    "raw": s.raw_ok,
                    "extracted": s.text_ok,
                    "literal_present": any(literal in rc.fold(t) for (t,) in rows),
                    "literal_safe": any(literal in rc.fold(t) for t in visible),
                    "literal_in_question": literal in rc.fold(q["query"]),
                    "no_safe_body": not visible,
                    "cited_hashes": bool(targets)
                    and all(
                        registry[v].official and registry[v].text_ok for v in targets
                    ),
                }
    finally:
        db.dispose()
    for k, row in cases.items():
        row["label_collision"] = len(groups[runs[k]["question"]]) > 1
    report = {
        "versions": len(registry),
        "counts": {
            k: Counter(r[k] for r in cases.values()) for k in next(iter(cases.values()))
        },
        "cases": cases,
    }
    print(report["versions"], report["counts"])
    with (HERE / f"{label}-registry.json").open("x") as f:
        json.dump(report, f, indent=2)


if __name__ == "__main__":
    import sys

    audit(sys.argv[1])

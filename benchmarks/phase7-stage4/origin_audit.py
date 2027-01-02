"""Compare the frozen archive with original collection provenance, read only."""

import json
from collections import Counter

from app.knowledge.common import stable_id
from archive_registry import ROOT, fixture, valid_file
from compare import read
from locator import official_url, title_key
from replay import HERE, key, rc
from sqlalchemy import text


def inventory():
    result = {}
    for file in (ROOT / "data/manifests").glob("*/*.json"):
        resource = json.loads(file.read_bytes())
        for v in resource["versions"]:
            version = stable_id(resource["resource_id"], v["artifact_id"])
            if version in result:
                raise ValueError("duplicate manifest")
            result[version] = v
    return result


def inspect(v, r):
    if not valid_file(v["extracted_path"], r.extracted_hash):
        raise ValueError("bad extraction")
    meta = json.loads((ROOT / v["extracted_path"]).read_bytes())["provenance"]
    if not (
        v["http_status"] == 200
        and v["artifact_id"] == v["content_hash"] == r.artifact_id
        and v["source_id"] == r.source_id
        and v["source_url"] == r.url
        and v["final_url"] == r.final_url
        and official_url(r.url, r.source_id)
        and official_url(r.final_url, r.source_id)
        and r.raw_path == v["raw_path"]
        and r.extracted_path == v["extracted_path"]
        and all(
            v[k] == meta[k]
            for k in (
                "artifact_id",
                "source_url",
                "final_url",
                "resource_id",
                "source_id",
            )
        )
    ):
        raise ValueError("unconfirmed archive origin")
    if not v["raw_path"] and v["retention_status"] == "extracted-only":
        return "extraction only"
    if not valid_file(v["raw_path"], v["stored_hash"]):
        raise ValueError("stored hash mismatch")
    return v["retention_status"]


def run(label="precise"):
    if label not in {"precise", "guide", "reader"}:
        raise ValueError("unknown population")
    index = inventory()
    db = rc.connect()
    try:
        with db.connect() as c:
            sources = {
                key(x.id): x
                for x in c.execute(
                    text(
                        "select v.*,r.source_id,r.url from kb_version v join kb_resource r on r.id=v.resource_id where v.active"
                    )
                )
            }
    finally:
        db.dispose()
    ref = {r["id"]: r for r in read(label)}
    result = {}
    checked = {}
    for q in fixture():
        if q["component"] != "grounding":
            continue
        case = q["id"]
        r = ref[case]
        (exp,) = q["expect"]["evidence"]
        src = sources[key(exp["version_id"])]
        assert (
            src.id == exp["version_id"]
            and src.url == exp["url"]
            and key(q["query"]) == r["question"]
        )
        aliases = []
        for k in set(r["expected"]) | {k for vs, _ in r["citations"] for k in vs}:
            t = sources[k]
            if k not in checked:
                checked[k] = inspect(index[t.id], t)
            if t.id != src.id and t.url == src.final_url:
                aliases.append(
                    {
                        "destination": k,
                        "same_capture": t.artifact_id == src.artifact_id,
                        "same_title": title_key(src.title) == title_key(t.title),
                        "same_year": src.academic_year == t.academic_year,
                        "same_text": t.document_id == src.document_id,
                    }
                )
        result[case] = {
            "version": key(src.id),
            "review": src.review_status,
            "archive": checked[key(src.id)],
            "aliases": aliases,
        }
    print(
        len(checked),
        Counter(x["archive"] for x in result.values()),
        [(k, v["aliases"]) for k, v in result.items() if v["aliases"]],
    )
    with (
        HERE / ("origin-audit.json" if label == "precise" else f"{label}-origin.json")
    ).open("x") as f:
        json.dump({"checked": len(checked), "cases": result}, f, indent=2)


if __name__ == "__main__":
    import sys

    run(
        "reader"
        if "--reader" in sys.argv
        else "guide"
        if "--guide" in sys.argv
        else "precise"
    )

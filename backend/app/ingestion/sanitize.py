"""Replace pre-sanitization HTML snapshots created during the initial run."""

from .__main__ import (
    DATA,
    ROOT,
    asset_path,
    atomic,
    configs,
    digest,
    inventory,
    manifest,
    read_json,
    save,
)
from .extract import PLACEMENT_REPORT, extract, safe_html_snapshot


def main():
    replaced = set()
    for key in configs():
        for record in inventory(key).values():
            changed = False
            for version in record["versions"]:
                if version["kind"] != "html" or not version["raw_path"]:
                    continue
                placement = version["final_url"].split("?", 1)[0] == PLACEMENT_REPORT
                if "stored_hash" in version and not placement:
                    continue
                path = asset_path(version["raw_path"], "raw")
                body = path.read_bytes()
                assert path.parent == DATA / "raw" / "objects"
                assert path.name == digest(body) + ".html"
                if placement:
                    assert digest(body) == version.get("stored_hash", version["content_hash"])
                    item, _ = extract("html", body, version["final_url"])
                    assert item["extraction_only"]
                    version.update(
                        raw_path=None,
                        stored_hash=None,
                        stored_size=0,
                        retention_status="extracted-only",
                        extraction_status="partial",
                        document_title=item["title"],
                        warnings=item["warnings"],
                    )
                    extracted = asset_path(version["extracted_path"], "extracted")
                    save(extracted, {"schema_version": 1, "provenance": version, **item})
                    replaced.add(path)
                    changed = True
                    continue
                assert digest(body) == version["content_hash"]
                snapshot = safe_html_snapshot(body, version["final_url"])
                snapshot_hash = digest(snapshot)
                target = path.with_name(snapshot_hash + ".html")
                atomic(target, snapshot)
                version.update(
                    raw_path=target.relative_to(ROOT).as_posix(),
                    stored_hash=snapshot_hash,
                    stored_size=len(snapshot),
                    retention_status="local-sanitized-html",
                )
                extracted = asset_path(version["extracted_path"], "extracted")
                content = read_json(extracted)
                content["provenance"] = version
                save(extracted, content)
                replaced.add(path)
                changed = True
            if changed:
                manifest(record)
    still_referenced = {
        asset_path(v["raw_path"], "raw")
        for key in configs()
        for r in inventory(key).values()
        for v in r["versions"]
        if v["raw_path"]
    }
    cleaned = 0
    for path in sorted(replaced - still_referenced):
        # These are exact content-addressed scratch versions replaced above.
        assert path.parent == DATA / "raw" / "objects"
        path.unlink()
        cleaned += 1
    print(
        "Replaced original HTML snapshots:", len(replaced), "removed superseded originals:", cleaned
    )


if __name__ == "__main__":
    main()

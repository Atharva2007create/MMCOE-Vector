"""Move out-of-scope historical CET artefacts outside the evidence handover."""

from collections import Counter

from .__main__ import DATA, OUT_OF_SCOPE_CET, asset_path, configs, inventory, manifest, now


def main():
    inventories = {key: inventory(key) for key in configs()}
    references = Counter(
        v["raw_path"]
        for records in inventories.values()
        for r in records.values()
        for v in r["versions"]
        if v["raw_path"]
    )
    count = 0
    for record in inventories["MAHA_CET"].values():
        if not OUT_OF_SCOPE_CET.search(record["source_url"]) or not record["versions"]:
            continue
        for version in record["versions"]:
            for kind, field in (("raw", "raw_path"), ("extracted", "extracted_path")):
                path = version[field]
                if not path or (kind == "raw" and references[path] > 1):
                    continue
                source = asset_path(path, kind)
                target = (DATA / "reports" / "quarantine" / kind / source.name).resolve()
                if not target.is_relative_to((DATA / "reports" / "quarantine").resolve()):
                    raise ValueError("quarantine target outside data boundary")
                target.parent.mkdir(parents=True, exist_ok=True)
                if source.exists() and not target.exists():
                    source.replace(target)
        record["excluded_artifact_ids"] = [v["artifact_id"] for v in record["versions"]]
        record["versions"] = []
        record["status"] = "restricted"
        record["last_attempt"] = {
            "at": now(),
            "http_status": None,
            "reason": "scope exclusion: unrelated CET programme",
        }
        manifest(record)
        count += 1
    print("Out-of-scope documents quarantined:", count)


if __name__ == "__main__":
    main()

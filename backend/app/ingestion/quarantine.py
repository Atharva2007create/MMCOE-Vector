"""Move out-of-scope artifacts outside the evidence handover."""

from .__main__ import (
    DATA,
    OUT_OF_SCOPE_CET,
    asset_path,
    candidate_resource,
    configs,
    inventory,
    manifest,
    now,
)


def exclusion_reason(record):
    url = record["source_url"]
    if candidate_resource(url, record["discovery_label"], record["referring_url"]):
        return "privacy exclusion: individual or eligibility roster resource"
    if record["source_id"] == "MAHA_CET" and OUT_OF_SCOPE_CET.search(url):
        return "scope exclusion: unrelated CET programme"
    return None


def main():
    entries = [
        (record, exclusion_reason(record))
        for key in configs()
        for record in inventory(key).values()
    ]
    retained = {
        v["raw_path"]
        for record, reason in entries
        if not reason
        for v in record["versions"]
        if v["raw_path"]
    }
    count = 0
    for record, reason in entries:
        if not reason or (record["status"] == "restricted" and not record["versions"]):
            continue
        for version in record["versions"]:
            for kind, field in (("raw", "raw_path"), ("extracted", "extracted_path")):
                path = version[field]
                if not path or (kind == "raw" and path in retained):
                    continue
                source = asset_path(path, kind)
                target = (DATA / "reports" / "quarantine" / kind / source.name).resolve()
                if not target.is_relative_to((DATA / "reports" / "quarantine").resolve()):
                    raise ValueError("quarantine target outside data boundary")
                target.parent.mkdir(parents=True, exist_ok=True)
                if source.exists() and not target.exists():
                    source.replace(target)
        if record["versions"]:
            record["excluded_artifact_ids"] = [v["artifact_id"] for v in record["versions"]]
        record["attempt_before_exclusion"] = record.get("last_attempt")
        record["versions"] = []
        record["status"] = "restricted"
        record["last_attempt"] = {
            "at": now(),
            "http_status": None,
            "reason": reason,
        }
        manifest(record)
        count += 1
    print("Excluded resources reconciled:", count)


if __name__ == "__main__":
    main()

import argparse
import hashlib
import json
import re
import shutil
import tempfile
import uuid
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit

import httpx

from .access import AGENT, CANDIDATES, PRIVATE, CollectionError, Fetcher, canonical, in_scope
from .extract import document_kind, extract, public_cet_pdf, safe_html_snapshot

ROOT = Path(__file__).resolve().parents[3]
CONFIG = ROOT / "config" / "sources"
DATA = ROOT / "data"
KEYWORDS = {
    "MMCOE": r"admission|cut[- ]?off|eligib|brochure|fee|intake|institute|about|depart|"
    r"computer|mechanical|electrical|curricul|faculty|laborator|placement|"
    r"calendar|syllabus|internship|library|hostel|campus|canteen|sport|"
    r"research|innovation|club|international|grievance|ragging|recognition|"
    r"autonom|accredit|contact|naac|nba|nirf|mentor|entrepreneur|academic|scholarship",
    "MAHA_CET": r"06156|cut[- ]?off|seat matrix|seatmatrix|sanction|institute.summary|"
    r"engineering|b\.?(?:e|tech)\b|technical education|mht[- ]?cet|"
    r"brochure|admission|scrutiny|schedule|vacan|helpdesk|संगणक|अभियांत्रिकी",
    "NTA_JEE": r"jee.main|bulletin|faq|syllabus|paper.1|advisory|normaliz|normalis|"
    r"notice|schedule|correction|information|contact|archive",
    "MAHADBT": r"scheme|udyog|scholarship|shishyavrutti|vasatigruh|panjabrao|"
    r"freeship|reimburse|technical.education|.accommodation|maintenance",
    "MAHA_FRA": r"6156|fee|regulat|decision|approved|archive|grievance|contact|quota",
}
NOISE = re.compile(
    r"\.(?:jpg|jpeg|png|gif|svg|webp|css|js|zip|rar|exe|mp4|docm|xlsm)(?:$|\?)|"
    r"/(?:wp-json|wp-admin|xmlrpc|feed|tag|author|search)(?:[/?.]|$)|"
    r"question.paper|question.bank|scorecard",
    re.I,
)
CANDIDATE_RESOURCE = re.compile(
    r"candidate.?list|individual.?allotment|provisional[-_ ]allotment[-_ ]list|"
    r"merit[-_ ]list|CAPR-[IV]+_|eligibili?ty[-_. ]*(?:number|no)(?=[-_. /?]|$)|"
    r"sortby[-_. ]*(?:surname|first[-_. ]*name)",
    re.I,
)
MMCOE_ELIGIBILITY_INDEX = "https://mmcoe.edu.in/facilities/students-eligibility-numbers/"
OUT_OF_SCOPE_CET = re.compile(r"aac[-_ ]cet|b[-_ ]design[-_ ]cet|dpn[-_ ]cet", re.I)


def digest(value):
    return hashlib.sha256(value).hexdigest()


def now():
    return datetime.now(UTC).isoformat()


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def atomic(path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        staging = Path(tmp.name)
        tmp.write(payload)
    try:
        staging.replace(path)
    finally:
        staging.unlink(missing_ok=True)


def save(path, value):
    atomic(path, (json.dumps(value, ensure_ascii=False, indent=2, default=str) + "\n").encode())


def configs():
    existing = {item["id"]: item for item in read_json(CONFIG / "registry.json")["sources"]}
    return {
        key: {**existing[key], **value}
        for key, value in read_json(CONFIG / "collection.json")["sources"].items()
    }


def manifest_dir(key):
    return DATA / "manifests" / key.lower()


def inventory(key):
    return {r["source_url"]: r for p in manifest_dir(key).glob("*.json") if (r := read_json(p))}


def manifest(record):
    save(manifest_dir(record["source_id"]) / (record["resource_id"] + ".json"), record)


def enqueue(queue, key, url, depth, parent, title=""):
    if url not in queue:
        record = {
            "schema_version": 1,
            "source_id": key,
            "source_url": url,
            "resource_id": digest(f"{key}\n{url}".encode()),
            "discovered_at": now(),
            "referring_url": parent,
            "discovery_label": title,
            "depth": depth,
            "status": "pending",
            "versions": [],
        }
        queue[url] = record
        manifest(record)


def asset_path(relative, directory):
    path = (ROOT / relative).resolve()
    if not path.is_relative_to((DATA / directory).resolve()):
        raise ValueError("artifact path outside its data boundary")
    return path


def intact(entry):
    try:
        extracted = asset_path(entry["extracted_path"], "extracted")
        if not entry["raw_path"]:
            return extracted.is_file() and entry["retention_status"] == "extracted-only"
        raw = asset_path(entry["raw_path"], "raw")
        return (
            raw.stat().st_size == entry.get("stored_size", entry["file_size"])
            and digest(raw.read_bytes()) == entry.get("stored_hash", entry["content_hash"])
            and extracted.is_file()
        )
    except (KeyError, OSError, ValueError):
        return False


def retain(record, result, headers, body, decoded, kind, run_id):
    fingerprint = digest(body)
    stored = safe_html_snapshot(body, result) if kind == "html" else body
    stored_hash = digest(stored)
    raw = DATA / "raw" / "objects" / f"{stored_hash}.{kind}"
    extracted = (
        DATA
        / "extracted"
        / record["source_id"].lower()
        / (f"{record['resource_id']}-{fingerprint}.json")
    )
    recent = next((v for v in record["versions"] if v["content_hash"] == fingerprint), {})
    observed_at = now()
    entry = {
        "artifact_id": fingerprint,
        "content_hash": fingerprint,
        "file_size": len(body),
        "stored_size": 0 if decoded.get("extraction_only") else len(stored),
        "stored_hash": None if decoded.get("extraction_only") else stored_hash,
        "source_id": record["source_id"],
        "resource_id": record["resource_id"],
        "source_url": record["source_url"],
        "referring_url": record["referring_url"],
        "final_url": result,
        "retrieved_at": recent.get("retrieved_at", observed_at),
        "last_observed_at": observed_at,
        "http_status": 200,
        "content_type": headers["content-type"],
        "transport_content_type": headers.get("x-local-transport-content-type"),
        "kind": kind,
        "document_title": decoded["title"],
        "language": decoded["language"],
        "academic_year": decoded["academic_year"],
        "examination_year": decoded["examination_year"],
        "publication_date": decoded["publication_date"],
        "effective_date": None,
        "last_modified": headers.get("last-modified"),
        "applicability": "unknown; year is extraction metadata, not current applicability",
        "page_count": len(decoded["pages"]) or None,
        "source_page_count": decoded.get("source_page_count", len(decoded["pages"]) or None),
        "raw_path": None if decoded.get("extraction_only") else raw.relative_to(ROOT).as_posix(),
        "extracted_path": extracted.relative_to(ROOT).as_posix(),
        "extraction_method": {"html": "beautifulsoup", "pdf": "pdfplumber", "xlsx": "openpyxl"}.get(
            kind, kind
        ),
        "extraction_status": "partial" if len(decoded["warnings"]) > 1 else "extracted",
        "retention_status": (
            "extracted-only"
            if decoded.get("extraction_only")
            else "local-sanitized-html"
            if kind == "html"
            else "local-only"
        ),
        "review_required": True,
        "warnings": decoded["warnings"],
        "relevance_tags": record["relevance_tags"],
        "run_id": run_id,
    }
    if entry["raw_path"] and (not raw.is_file() or digest(raw.read_bytes()) != stored_hash):
        atomic(raw, stored)
    save(extracted, {"schema_version": 1, "provenance": entry, **decoded})
    record["versions"] = [v for v in record["versions"] if v["content_hash"] != fingerprint] + [
        entry
    ]
    record.update(
        status="collected", last_attempt={"http_status": 200, "at": observed_at}, run_id=run_id
    )
    manifest(record)


def candidate_resource(url, label, referrer):
    if referrer == MMCOE_ELIGIBILITY_INDEX and urlsplit(url).path.lower().endswith(".pdf"):
        return True
    return bool(CANDIDATE_RESOURCE.search(unquote(url + " " + label)))


def discover_links(links, record, result, queue, scopes):
    key = record["source_id"]
    for target, label in links:
        url = canonical(urljoin(result, target))
        if key == "MAHA_CET" and url and OUT_OF_SCOPE_CET.search(unquote(url + " " + label)):
            continue
        if (
            not url
            or not in_scope(url, scopes)
            or NOISE.search(url)
            or NOISE.search(label)
            or candidate_resource(url, label, result)
            or not (re.search(KEYWORDS[key], unquote(url + " " + label), re.I) or "sitemap" in url)
        ):
            continue
        if PRIVATE.search(unquote(url)):
            continue
        if CANDIDATES.search(label):
            # Omit candidate-linked URLs or labels rather than writing them to the index.
            continue
        enqueue(queue, key, url, record["depth"] + 1, result, label)


def collect(key, cfg, args, run_id):
    queue = inventory(key)
    seed_urls = {seed if isinstance(seed, str) else seed["url"] for seed in cfg["seeds"]}
    for seed in cfg["seeds"]:
        if isinstance(seed, str):
            enqueue(queue, key, seed, 0, None)
        else:
            enqueue(queue, key, seed["url"], 0, seed.get("referrer"), seed.get("title", ""))
    attempted = set()
    with httpx.Client(
        headers={"User-Agent": AGENT + "/1.0 (official admissions evidence)"},
        follow_redirects=False,
        trust_env=False,
    ) as client:
        fetcher = Fetcher(
            client,
            cfg["scopes"],
            delay=args.delay,
            timeout=args.timeout,
            max_bytes=args.max_mib * 1024**2,
            retries=args.retries,
            budget=args.requests,
        )
        while len(attempted) < args.limit and fetcher.remaining > 0:
            choices = [
                r
                for r in queue.values()
                if r["source_url"] not in attempted
                and (not args.resource or r["source_url"] == args.resource)
                and (not args.label or args.label.search(r["discovery_label"]))
                and r["depth"] <= args.depth
                and (
                    args.command != "retry"
                    or r["status"] == "failed"
                    or r.get("last_attempt", {}).get("reason")
                    == "redirect or resource outside approved public scope"
                    or (
                        r.get("last_attempt", {}).get("http_status") == 400
                        and urlsplit(r["source_url"]).hostname
                        == "cappublicdocs2026.blob.core.windows.net"
                    )
                    or (
                        args.resource == r["source_url"]
                        and r.get("last_attempt", {}).get("http_status") == 200
                    )
                )
                and (
                    r["status"] == "pending"
                    or (
                        r["status"] == "collected"
                        and (args.refresh or not intact(r["versions"][-1]))
                    )
                    or args.command == "retry"
                )
            ]
            if not choices:
                break
            record = min(
                choices,
                key=lambda r: (
                    r["source_url"] not in seed_urls,
                    r["depth"],
                    not bool(
                        re.search(
                            r"06156|6156|bulletin|brochure|cutoff|scheme|fee",
                            r["source_url"] + " " + r["discovery_label"],
                            re.I,
                        )
                    ),
                ),
            )
            url = record["source_url"]
            attempted.add(url)
            record["relevance_tags"] = cfg["knowledge_domains"]
            record["run_id"] = run_id
            try:
                if candidate_resource(url, record["discovery_label"], record["referring_url"]):
                    raise CollectionError("candidate-level resource excluded before fetch")
                if NOISE.search(url) or NOISE.search(record["discovery_label"]):
                    raise CollectionError("resource outside approved public scope")
                if key == "MAHA_CET" and OUT_OF_SCOPE_CET.search(unquote(url)):
                    raise CollectionError("resource outside approved public scope")
                if shutil.disk_usage(ROOT).free < 512 * 1024**2:
                    raise CollectionError("reserved disk space reached")
                result, headers, body = fetcher.fetch(url)
                kind = document_kind(headers.get("content-type", ""), body)
                if key == "MAHA_CET" and kind == "html" and args.command != "discover":
                    payload = public_cet_pdf(result, body, fetcher.max_bytes)
                    if payload is not None:
                        headers = {
                            **headers,
                            "x-local-transport-content-type": headers["content-type"],
                            "content-type": "application/pdf",
                        }
                        kind, body = "pdf", payload
                if args.command == "discover" and kind not in {"html", "xml"}:
                    record["discovery_media"] = kind
                    manifest(record)
                    continue
                decoded, links = extract(kind, body, result, record["discovery_label"])
                retain(record, result, headers, body, decoded, kind, run_id)
                discover_links(links, record, result, queue, cfg["scopes"])
            except CollectionError as exc:
                reason = str(exc)
                record["status"] = (
                    "restricted"
                    if exc.status in {401, 403}
                    or any(
                        term in reason
                        for term in (
                            "candidate-level",
                            "robots",
                            "interstitial",
                            "approved public scope",
                        )
                    )
                    else "failed"
                )
                record["last_attempt"] = {"at": now(), "http_status": exc.status, "reason": reason}
                manifest(record)
            except Exception as exc:
                record.update(
                    status="failed",
                    last_attempt={
                        "at": now(),
                        "http_status": None,
                        "reason": "processing error: " + type(exc).__name__,
                    },
                )
                manifest(record)
            if len(attempted) % 10 == 0:
                print(key, "attempted", len(attempted), "inventory", len(queue), flush=True)
    counts = Counter(r["status"] for r in queue.values())
    print(key, "attempted", len(attempted), dict(counts), flush=True)
    return dict(counts)


def stats(assembled):
    counts = {}
    raw = {}
    extracted = {}
    for key, records in assembled.items():
        states = Counter(r["status"] for r in records)
        entries = [r["versions"][-1] for r in records if r["versions"]]
        counts[key] = {
            "discovered": len(records),
            **{s: states[s] for s in ("pending", "collected", "restricted", "failed")},
            "formats": {},
            "pdf_pages": 0,
            "tables": 0,
            "rows": 0,
            "duplicates_within_source": 0,
            "years": [],
            "raw_bytes": 0,
            "extracted_bytes": 0,
            "partial": 0,
        }
        seen = set()
        years = set()
        formats = Counter()
        for v in entries:
            counts[key]["partial"] += v["extraction_status"] == "partial"
            counts[key]["duplicates_within_source"] += v["content_hash"] in seen
            if v["academic_year"]:
                years.add(v["academic_year"])
            if v["content_hash"] in seen:
                continue
            seen.add(v["content_hash"])
            formats[v["kind"]] += 1
            counts[key]["raw_bytes"] += v.get("stored_size", v["file_size"])
            counts[key]["pdf_pages"] += v["page_count"] or 0
            if v["raw_path"]:
                raw[v["raw_path"]] = v.get("stored_size", v["file_size"])
            path = asset_path(v["extracted_path"], "extracted")
            if path.exists():
                item = read_json(path)
                extracted[v["extracted_path"]] = path.stat().st_size
                counts[key]["extracted_bytes"] += path.stat().st_size
                tables = item["tables"] + [t for page in item["pages"] for t in page["tables"]]
                counts[key]["tables"] += len(tables)
                counts[key]["rows"] += sum(len(t["rows"]) for t in tables)
        counts[key]["years"] = sorted(years)
        counts[key]["formats"] = dict(formats)
    return {
        "schema_version": 1,
        "sources": counts,
        "unique_raw_objects": len(raw),
        "raw_bytes_current": sum(raw.values()),
        "extracted_bytes_counted": sum(extracted.values()),
    }


def report(assembled):
    details = stats(assembled)
    out = DATA / "reports"
    save(out / "source-summary.json", details)
    save(out / "resource-inventory.json", {"schema_version": 1, "sources": assembled})
    failures = [
        item
        for resources in assembled.values()
        for item in resources
        if item["status"] in {"failed", "restricted"}
    ]
    save(out / "failed-resources.json", {"schema_version": 1, "resources": failures})
    save(
        out / "academic-years.json",
        {
            "schema_version": 1,
            "entries": [
                v for records in assembled.values() for r in records for v in r["versions"]
            ],
        },
    )
    groups = {}
    for records in assembled.values():
        for r in records:
            for v in r["versions"]:
                groups.setdefault(v["content_hash"], []).append(
                    {
                        "source_url": r["source_url"],
                        "source_id": r["source_id"],
                        "raw_path": v["raw_path"],
                    }
                )
    save(
        out / "duplicates.json",
        {
            "schema_version": 1,
            "groups": {key: group for key, group in groups.items() if len(group) > 1},
        },
    )
    print(json.dumps(details, indent=2))


def offline(assembled, command, kind=None):
    problems = 0
    verified = 0
    registered = configs()
    for key, records in assembled.items():
        for r in records:
            if (
                r.get("schema_version") != 1
                or r.get("source_id") != key
                or r.get("status") not in {"pending", "collected", "restricted", "failed"}
                or not in_scope(canonical(r["source_url"]), registered[key]["scopes"])
                or r.get("resource_id") != digest(f"{key}\n{r['source_url']}".encode())
            ):
                problems += 1
                print("Invalid manifest:", r.get("resource_id"))
                continue
            for v in r["versions"]:
                if kind and v["kind"] != kind:
                    continue
                try:
                    assert r["source_id"] == key and canonical(r["source_url"]) == r["source_url"]
                    assert v["source_id"] == key and v["resource_id"] == r["resource_id"]
                    assert v["artifact_id"] == v["content_hash"]
                    assert re.fullmatch(r"[0-9a-f]{64}", v["content_hash"])
                    assert in_scope(canonical(v["final_url"]), registered[key]["scopes"])
                    assert datetime.fromisoformat(v["retrieved_at"]).tzinfo is not None
                    assert intact(v)
                    path = asset_path(v["extracted_path"], "extracted")
                    if command == "extract" and v["raw_path"]:
                        body = asset_path(v["raw_path"], "raw").read_bytes()
                        item, _ = extract(v["kind"], body, v["final_url"], r["discovery_label"])
                        v.update(
                            document_title=item["title"],
                            language=item["language"],
                            academic_year=item["academic_year"],
                            examination_year=item["examination_year"],
                            publication_date=item["publication_date"],
                            page_count=len(item["pages"]) or None,
                            source_page_count=item.get(
                                "source_page_count", len(item["pages"]) or None
                            ),
                            warnings=item["warnings"],
                            extraction_status="partial"
                            if len(item["warnings"]) > 1
                            else "extracted",
                        )
                        save(path, {"schema_version": 1, "provenance": v, **item})
                        manifest(r)
                    item = read_json(path)
                    assert item["provenance"]["content_hash"] == v["content_hash"]
                    assert item["provenance"]["source_url"] == r["source_url"]
                    assert len(item["pages"]) == (v["page_count"] or 0)
                    page_numbers = [p["page"] for p in item["pages"]]
                    assert page_numbers == sorted(set(page_numbers))
                    assert all(
                        0 < page <= v.get("source_page_count", v["page_count"])
                        for page in page_numbers
                    )
                    assert all(
                        "row" in row and "cells" in row for t in item["tables"] for row in t["rows"]
                    )
                    verified += 1
                except (AssertionError, ValueError, OSError, KeyError, CollectionError):
                    print("Artifact verification failed:", r["resource_id"], v["artifact_id"])
                    problems += 1
    print(f"Verified artifacts: {verified}; errors: {problems}")
    return 1 if problems or not verified else 0


def main():
    sources = configs()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "command",
        choices=(
            "list",
            "discover",
            "collect",
            "resume",
            "retry",
            "smoke",
            "extract",
            "report",
            "validate",
        ),
    )
    parser.add_argument("--source", choices=["all", *sources], default="all")
    parser.add_argument("--limit", type=int, default=65, help="per-source resource attempts")
    parser.add_argument("--requests", type=int, default=110, help="per-source HTTP request budget")
    parser.add_argument("--depth", type=int, default=3)
    parser.add_argument("--delay", type=float, default=1.25)
    parser.add_argument("--timeout", type=float, default=14)
    parser.add_argument("--max-mib", type=int, default=28)
    parser.add_argument("--retries", type=int, default=1)
    parser.add_argument("--refresh", action="store_true")
    parser.add_argument("--resource", help="process only an already discovered URL")
    parser.add_argument("--label", type=re.compile, help="filter the discovered resource labels")
    parser.add_argument("--kind", choices=("html", "pdf", "xml", "csv", "xlsx", "txt"))
    args = parser.parse_args()
    if not (
        args.delay >= 1
        and 0 < args.timeout <= 30
        and 0 < args.max_mib <= 64
        and 0 <= args.retries <= 3
        and args.limit > 0
        and args.requests > 0
        and args.depth >= 0
    ):
        parser.error("collection controls outside the supported bounds")
    selected = [args.source] if args.source != "all" else list(sources)
    if args.resource and (args.source == "all" or canonical(args.resource) != args.resource):
        parser.error("--resource requires an exact HTTPS URL and a single source")
    if args.command == "list":
        for key in selected:
            print(key, sources[key]["url"])
        return 0
    if args.command in {"report", "validate", "extract"}:
        assembled = {key: list(inventory(key).values()) for key in selected}
        if args.command == "report":
            report(assembled)
            return 0
        return offline(assembled, args.command, args.kind)
    if args.command == "smoke":
        args.limit = min(args.limit, 3)
        args.requests = min(args.requests, 12)
    run_id = uuid.uuid4().hex
    log = DATA / "logs" / (run_id + ".json")
    result = {
        "schema_version": 1,
        "run_id": run_id,
        "started_at": now(),
        "sources": {},
        "command": args.command,
    }
    save(log, result)
    for key in selected:
        result["sources"][key] = collect(key, sources[key], args, run_id)
        save(log, result)
    result["finished_at"] = now()
    save(log, result)
    return (
        2
        if any(
            c.get("pending") or c.get("failed") or c.get("restricted") or not c.get("collected")
            for c in result["sources"].values()
        )
        else 0
    )


if __name__ == "__main__":
    raise SystemExit(main())

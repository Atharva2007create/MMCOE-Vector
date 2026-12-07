# Phase 1 official-source collection

The collector runs independently of PostgreSQL, Docker and the frontend. The Phase 0 registry supplies the five authority families. `config/sources/collection.json` supplies source-specific seeds, official referrers and explicit linked host/path restrictions. Navigation, sitemaps and relevant public links extend the inventory. Verify website policies before expanding the scope. Exact linked records include the relevant CAP, NTA and FRA documents and tables.

## Run from the backend directory

Use the repository's virtual environment. The commands below assume it is activated.

```powershell
python -m pip install -r requirements-ingestion.lock
python -m app.ingestion list
python -m app.ingestion smoke --source MMCOE
python -m app.ingestion discover --source MAHA_CET --limit 20
python -m app.ingestion collect --source NTA_JEE --limit 40 --requests 80
python -m app.ingestion collect --source all --limit 65 --requests 110
python -m app.ingestion resume --source MAHADBT --limit 35
python -m app.ingestion retry --source MAHA_FRA --limit 10 --retries 1
python -m app.ingestion collect --source MAHA_CET --label '(?i)cut.?off|seat.?matrix|vacan' --refresh --max-mib 64
python -m app.ingestion extract
python -m app.ingestion extract --kind html
python -m app.ingestion validate
python -m app.ingestion report
python -m app.ingestion.coverage
python -m app.ingestion.audit
```

Discovery stores checked site pages and inventories eligible document links. A subsequent collect or resume fetches the queued documents. Use `--resource` for an exact queued URL or `--label` to match a discovered label with a regular expression. Check the run log and resource manifest for pending and failed outcomes before choosing another bounded run. Use one process per authority. Request pacing is sequential per host, with a minimum one-second delay. Requests have budgets, timeouts, response size bounds and bounded retries. The fetcher verifies each redirect, checks robots directives and declines blocked responses. The exact CAP Blob scope accounts for the server's structural HTTP 400 on the root robots path. The collector does not send credentials or replay opaque access tokens.

## Storage and provenance

- `data/raw/objects/` contains local SHA-256 keyed documents. HTML snapshots exclude scripts, form inputs and token-bearing links and carry the retained SHA-256 separately from the fetched SHA-256.
- The approved 2024–25 and 2025–26 CET viewers include base64-encoded PDF bytes in their HTML. The collector validates the decoded PDF and records the public viewer URL and transport content type alongside the retained file hash.
- `data/extracted/<source>/` holds versioned source-language text with titles, headings and raw tabular rows. PDF page numbers and table bounding boxes are preserved. Workbook tables preserve sheet name, row, cell value and number format. Extraction does not perform admission calculations, formula evaluation or semantic normalization.
- `data/manifests/<source>/` holds one JSON checkpoint per resource, with discovered URL, referrer, final URL, source, attempt status, artifact hashes and paths, original and retained size, timestamps, academic year when clear, extraction method and warnings. Exact repeats reuse retained objects. Versions of changed responses remain traceable when collected with `--refresh`.
- `data/reports/` contains the full local inventory, failed resource list, academic-year index, exact duplicate groups, source reports, 15-domain and 47-category assessments, missing information and discrepancy review queue. `data/logs/` holds run IDs and per-source summaries.

To back up, close collection jobs and copy all five local data subdirectories together to a private local backup. Restore them to the same repository-relative paths, then run `validate`. These directories are ignored by Git.

## Limits and handover

Public navigation can contain forms and applicant-level files. The collector blocks known private URLs, candidate lists and risk-indicating field layouts. It holds unreadable PDFs for review. The college placement reports page retains its department-level table only because the page also contains named records. Keep the archive local and review it before broadening use.

JavaScript-only shells, unsupported old XLS and scans requiring OCR need separate permitted review. PDFs preserve raw table rows where detected, and aggregate CAP PDFs may retain only the text and tables from original pages matching MMCOE. The official original stays local. Use the source evidence, row/page references and gap reports when validating numerical records. The coverage script identifies candidate evidence without automatically declaring any category completely covered.

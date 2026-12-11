# Phase 7 benchmark and evidence

The frozen benchmark is `scenarios.jsonl`, with IDs and coverage in `manifest.json`. The three PSV files describe 100 admission and behaviour families independently from application output. Each has seven authored or rendered language forms. The 350/350 split keeps all forms of a family together. Different facts can share the same official document. Each row has an expected status, category and applicable archive anchor or typed value. Documentary locator cases require the requested archived source. Numerical cases require the labelled field and value on a block linked to that source. The benchmark uses synthetic prompts and stays outside the production source registry and retrieval index.

The automatic grade covers declared status, input form, output language, applicable intent and parameters, citation references, the requested archive anchor and exact labelled numerical values. Passing an archive locator case establishes the return of the pre-labelled source. Manual review is still required to establish full semantic claim support for descriptive passages, equivalent alternative sources and any unlabelled claims. The single-target retrieval grade counts the first ranked result linked to the annotated URL. Report this denominator separately from the structured and uncertainty cases.

From the repository root, use the existing Windows virtual environment and local knowledge base.

```powershell
.\.venv\Scripts\python.exe benchmarks/phase7/freeze.py
Set-Location backend
..\.venv\Scripts\python.exe -m app.chat.phase7_evaluate --split all --checkpoint ../data/reports/phase7-original.json
..\.venv\Scripts\python.exe -m app.chat.phase7_evaluate --split all --checkpoint ../data/reports/phase7-final.json
..\.venv\Scripts\python.exe -m app.chat.phase7_generation --checkpoint ../data/reports/phase7-generation.json
..\.venv\Scripts\python.exe -m app.knowledge.phase7_integrity --output ../data/reports/phase7-final-integrity.json --compare ../data/reports/phase7-baseline-integrity.json
```

Recreate the `original` checkpoint from the Phase 6 baseline application code. Recreate the `final` checkpoint from the Phase 7 correction. Use a fresh checkpoint filename for a changed dataset or implementation. The runner tracks the full dataset hash, Git revision, tracked application diff, completed rows and pending IDs. It appends results in batches and keeps the original independent held-out grades. The checkpoint files contain no raw applicant records or bearer tokens. Per-case results in this directory provide a smaller version of those local checkpoints.

After both runs complete, execute `.\.venv\Scripts\python.exe benchmarks/phase7/export.py` from the repository root to reproduce the per-case and aggregate files. The intermediate 206/700 checkpoint stays in local `data/reports/phase7-first-remediation.json`.

For browser and capacity checks, reuse the published local endpoints and check that the selected test does not overlap another test sharing the same chat rate quota.

```powershell
Set-Location ..
$env:SMOKE_FRONTEND_URL = 'http://127.0.0.1:3000'
node frontend/tests/browser-smoke.mjs
node frontend/tests/phase6-live-api.mjs
node frontend/tests/phase7-capacity.mjs data/reports/phase7-capacity.json
```

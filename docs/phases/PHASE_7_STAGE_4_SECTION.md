# Phase 7 Stage 4 — archive navigation and grounding

**Decision — reject promotion.** The private experiments did not recover any of the 32 strict misses. The public route, original reader, frozen questions, scorer and database remain unchanged. The new selectors are available only to the offline harness. Stage 3 stays open. This report does not grant acceptance, begin Stage 5 or authorize deployment.

Baseline d351b2f was clean. Each variant ran the same frozen 280 component cases including the 70 grounding requests. The harness verifies the dataset digest before replay. [Pairing and review keys](../../benchmarks/phase7-stage4/section4-revised.json) and [32 case traces](../../benchmarks/phase7-stage4/section4-traces.json) contain IDs, checks, hashes and positions only.

## Strict evaluation

| Private selector | Grounding | Literal | Exact source | Status | Four panels |
|---|---:|---:|---:|---:|---:|
| reader, retained reference | 38/70 | 38/70 | 53/70 | 60/70 | 243/280 |
| scope4, scope and privacy controls | 34/70 | 34/70 | 53/70 | 60/70 | 239/280 |
| links4, short pointers | 12/70 | 12/70 | 53/70 | 60/70 | 217/280 |
| cited4, conservative section spans | 19/70 | 19/70 | 53/70 | 60/70 | 224/280 |
| section4, context-aware section spans | 21/70 | 21/70 | 53/70 | 60/70 | 226/280 |

All five snapshots retain intent 70/70, conversation 70/70, parameters 65/70. The four components count grounding once. Claims, sources and statuses are subchecks. No variants gained strict passes versus reader. No source or status subcheck changed pass/fail. Actual reply dispositions did change in some cases below.

| Variant | Grounding and literal losses versus reader |
|---|---|
| scope4 | 08, 26, 69, 70 |
| links4 | 02, 04, 05, 07, 08, 11, 14, 15, 17, 24, 25, 26, 30, 32, 39, 40, 42, 46, 47, 51, 53, 57, 64, 66, 69, 70 |
| cited4 | 04, 05, 07, 08, 11, 13, 16, 24, 26, 30, 32, 39, 42, 46, 47, 53, 66, 69, 70 |
| section4 | 04, 05, 07, 08, 11, 24, 26, 30, 32, 39, 42, 46, 47, 53, 66, 69, 70 |

The narrower contextual rule recovered 13 and 16 relative to cited4. The four roster answers now cite titles only. In the previous blind AI review, 08, 26, 69 and 70 had privacy failures and the other 13 final losses had readability failures. Those findings explain the changes but do not validate the replacement answers. In 04, 05, 07, 24, 30, 32, 39, 42, 46, 53 and 66 the page request did not identify a specific body clause. The renderer removed generic excerpts, including the programme table from 42. In 11 and 47 the narrower excerpt checks lost the sampled line. These are recorded regressions. Retain the existing baseline for comparison, do not ship a selector that discloses unnecessary records, and do not restore unrelated text to gain literal credit.

## Implementation and audit boundary

- The scope gate adds explicit cycle and programme checks to existing year, route, department, authority and edition filters. It avoids asserting that an ambiguous document belongs to another course without evidence. The response gives a local-language direction or clarification. A generic link label asks for the containing page.
- Exact-document search binds active version, title, authority, URL, status, year and applicable section in SQL. It searches quoted anchors, a named section or document terms. The full-text query returns at most 24 rows and keeps at most eight screened matches. Privacy, injection, active-source, exact-row and request-local bindings are rechecked. Only explicit anchors can promote an additional body match. An unqualified link request remains a location request. The two-second PostgreSQL statement timeout remains unchanged.
- The redirect map retains the original and direct URL, both version IDs, authority, department, explicit programme tokens and year in request memory. The SQL join requires matching document, active chunk, locator, review tier and year. A stricter path check excludes cross-department redirects. Unknown programme or year metadata stays unknown. A valid alias is an archive navigation observation only. No additional authority or strict source credit is assigned.
- The final renderer uses row-bound official citations, section labels and complete labelled table cells. Generic resource requests get a title and citation. When a protected activity record is blocked, the selector checks for a verified alternative under the same constraints. No eligible verified internship index was found. Public year headings are still tentative alternatives. A generic interface label is insufficient to identify a document. There were no paid calls or new model requests.
- The 32-case trace records expected and selected version hashes, screened normalized span coordinates when present, attached references and the version, chunk, page, table, row and quote hashes for emitted excerpts. For the three missing candidates, the prior rank is reconstructed from the same request's original ordered section read before expansion. The earlier reader ledger retained only pool membership. Neither a historical rank nor an absent rank is invented.

## All 32 original misses

Every row below still fails the literal check. “Exact” means the keyed version was cited. “Status” means the scorer accepted the response disposition. The original keyed version is UNVERIFIED for every row except 12, which is PARTIALLY_VERIFIED.

| ID | Topic | Exact | Status | Disposition and limitation |
|---|---|---|---|---|
| 01 | Industrial visits | Yes | Yes | Six department references. No requested visit identifies the sampled row. |
| 03 | MHT-CET brochure | Yes | Yes | Target absent before and after, 16 → 23 candidates. Title pointer only. |
| 12 | Technical admissions brochure | Yes | Yes | Target absent, 15 → 22. No requested table or section. Extraction only. |
| 20 | DSE manual | No | Yes | Served the requested 2024–25 edition. The keyed filename says 2025–26. Needs independent adjudication. |
| 21 | M.HMCT brochure | No | No | Title year conflicts with file edition. Explicit request retained, no year substitution. |
| 22 | Course admissions | Yes | Yes | Linked historical section alternatives. Sampled body line omitted. |
| 23 | Guest lecture | Yes | Yes | Multiple departments, no specified event. |
| 27 | Faculty publications | Yes | Yes | Public page titles only. No individual publication requested. |
| 28 | Internships 2024–25 | No | Yes | Tentative public heading. A parent URL cannot authenticate a blocked file. |
| 31 | Academic council | Yes | Yes | Two file pointers. No member list reproduced. |
| 33 | Computer Engineering | No | Yes | Equivalent archive path, different version. Same question as 47 with another key. |
| 34 | Internships 2024–25 | No | Yes | Alternative department index only. No eligible verified replacement. |
| 35 | Guest lecture | Yes | Yes | Department options, no specified event or year. |
| 36 | Clarification notice | No | No | Unclear title. Asked which notice, without alleging a course mismatch. |
| 37 | Combined entrance brochure | No | No | Course scope exclusion retained. No unsupported link. |
| 38 | Internship workbook | No | No | Screened workbook. Asked for department to locate a public summary. |
| 41 | MoUs | Yes | Yes | Department alternatives. No identified organisation or outcome. |
| 43 | Information brochure | No | No | Generic title. Asked which notice without assigning a course. |
| 44 | Internship 2026–27 | No | Yes | Tentative alternative public heading only. |
| 48 | Student Desk syllabus | No | Yes | Excluded MBA to Computer redirect. Offered direct syllabus options. |
| 49 | Internship workbook | No | No | No verified public replacement. Department clarification. |
| 50 | Workshops | Yes | Yes | Relevant department options. Unrequested dated line omitted. |
| 52 | TE internship sheet | No | No | Protected sheet withheld. Department clarification. |
| 54 | Cybersecurity club | No | Yes | Same-content department alias. Direct page retained. |
| 55 | Guest lecture | Yes | Yes | Multiple departments. No requested date or event. |
| 56 | Admissions FAQ | Yes | Yes | FAQ file pointer. No particular FAQ was requested. |
| 58 | Internships 2021–22 | No | No | No screened public body. Department clarification. |
| 59 | Internship workbook | No | No | Same question as 38, different key. Same privacy constraint. |
| 60 | Employer feedback | Yes | Yes | Archive form pointer only. No respondent content or damaged extraction used. |
| 65 | Overall report | Yes | Yes | Target absent, 9 → 9. No specific statistic requested. |
| 67 | Curriculum | Yes | Yes | Document pointer, no course code or individual row requested. |
| 68 | Generic link | No | No | Asked where the control appears. No document inferred from the button label. |

## Separate review and source status

The baseline AI review, performed before this implementation, found 9/32 likely benchmark mismatches with all six dimensions passing, 13/32 language-only failures and 10/32 incomplete responses. It provided no human verdict and is not transferable to these new answers. No completed reviewer sheets for the candidate were supplied. **70/70 pending**, with no semantic score. The two shuffled blank CSVs and corresponding locally screened answer packets are in ignored data/reports/section4-forms. Use a different reviewer per letter. Keep both reviewers blind to this report, the expected answers, each other and machine scores. The sheets cover all 68 distinct response keys, including duplicate pairs mapped back to 70 rows. Including all cases avoids revealing which are contested. Of the 32 original misses, only 48 includes the literal in the question. Label overlap alone is not a semantic verdict.

The latest archive registry reconciled 119 expected and cited versions. 68/70 expected versions remain UNVERIFIED and two are PARTIALLY_VERIFIED, with no current-admissions authority inferred. The stricter span trace uses navigator.safe for a whole chunk. It excludes the match in 03 because of URL-bearing text even though the registry's less restrictive body screen accepted it. 12 and 65 have matching text elsewhere in the archive but no rank in the bounded lists. No new independently verified source-family panel was identified in the checkout or saved Stage 4 sets. No fresh transfer result is claimed.

Of 60 cited answers, 53/70 had exact source matches and two more mapped to equivalent archived destinations (55/70 diagnostic). The block audit checked 121 literal spans and 37 source-title pointers. These checks validate active references and text, not completeness or meaning. Ten answers had no citation. The four prior privacy failures now each supply one title reference and no quoted body. All 70 parameter requests passed the immediate parse and privacy-state audit. The strict scorer still expects seat fields in five first-person contexts.

## Protected results and latency

Ruff checks and formatting passed. 276 selected tests passed, 30 deselected, one Starlette test-client deprecation warning. The independent protected harness matched reader except the measured focused latency. Phase 2 retrieval 30/30 and structured 13/13, Phase 3 154/154, multilingual 140/140, held-out 70/70, numerical 35/35, citations 220/220, safety 21/21 and focused 18/18. Database fingerprints matched, including 246 facts, 19,355 chunks and 19,355 vectors. Six verified documentary facts remain. No writes to the knowledge base.

| Warm P95 (milliseconds) | All retrieval / service | Grounding retrieval / service |
|---|---:|---:|
| Reader single | 326.88 / 336.73 | 505.46 / 512.32 |
| Section single | 372.53 / 381.14 | 678.51 / 686.42 |
| Reader five users 1 | 627.16 / 635.16 | 950.97 / 957.45 |
| Reader five users 2 | 659.19 / 665.64 | 921.14 / 928.92 |
| Section five users 1, overlapping protected workload | 1088.19 / 1105.61 | 2150.44 / 2169.29 |
| Section five users 2, overlapping protected workload | 1495.67 / 1529.05 | 2189.74 / 2226.19 |
| Section five users 1, isolated | 988.20 / 999.09 | 1165.90 / 1175.45 |
| Section five users 2, isolated | 993.13 / 1006.84 | 1374.16 / 1392.76 |

Both first attempts exceeded the 2,000 ms grounding retrieval gate. Another variant's protected harness overlapped, so a second pair used the identical selector and workload after other database checks ended. This association does not establish sole causation. Both isolated runs passed and were still slower than the reader. All four section runs had zero errors, recorded retrieval failures, scoring drift and checked-out connections after execution. Cold preparation was measured separately (3,482 ms and 3,005 ms on first runs). These are application timings, not browser timings. No hosted inference was used. Stage 3 blockers and C092 have not been remediated here.

## Reproduction

Use fresh output locations in an isolated copy of the existing checkout. Output files use exclusive creation. Preserve original files. The first two concurrent runs overlapped the cited4 guard. For clean measurements, run sequentially as below with the existing virtual environment and database. The isolated flag changes only the filename. The final command checks blank sheets. Use completed independent copies and a third ballot for disputed fields when available.

```powershell
Set-Location 'C:\Users\Atharva\Documents\Codex\2026-12-06\ge\MMCOE-Vector'
$env:PYTHONUTF8='1'
$env:PYTHONPATH='backend;benchmarks/phase7-stage4'
$env:POSTGRES_HOST='127.0.0.1'
$env:POSTGRES_PORT='5432'
$env:OMP_NUM_THREADS='1'
$env:OMP_WAIT_POLICY='PASSIVE'
$py='.venv/Scripts/python.exe'
$b='benchmarks/phase7-stage4'
foreach ($name in 'scope4','links4','cited4','section4') {
    & $py "$b/replay.py" $name
    & $py -c "import clause_audit; clause_audit.main('reader','$name')"
    if ($name -in 'cited4','section4') {
        & $py "$b/concurrency.py" $name
        & $py "$b/guard.py" $name
    }
}
& $py -c "import concurrency; concurrency.run('section4', isolated=True)"
& $py "$b/section_audit.py"
& $py "$b/archive_registry.py" section4
& $py "$b/section_trace.py"
& $py -m ruff check $b
& $py -m ruff format --check $b
& $py -m pytest -q $b backend/tests/test_decision_retrieval.py backend/tests/test_chat.py backend/tests/test_published_guidance.py backend/tests/test_multilingual.py backend/tests/test_knowledge.py -m 'not integration' --tb=short
& $py "$b/review_votes.py" --section4 data/reports/section4-forms/blind-A.csv data/reports/section4-forms/blind-B.csv
```

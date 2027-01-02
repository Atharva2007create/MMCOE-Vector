# Phase 7 Stage 4 — private reader and evidence audit

Stage 4 remains open. Work started on synchronized master c5f208b. The [starting CI run](https://github.com/Atharva2007create/MMCOE-Vector/actions/runs/52722869397) passed all four jobs. Its result applies to that commit only. All changes here are confined to offline evaluation, private selectors and this report. The live chatbot, frozen scored questions and scorer, database, E5-small index and Stage 3 boundary are unchanged. Stage 5 was not started.

## Original frozen evaluation

| Score | Guide | Reader |
|---|---:|---:|
| Evidence grounding | 37/70 | 38/70 |
| Literal claim | 37/70 | 38/70 |
| Exact supporting version | 53/70 | 53/70 |
| Expected response status | 60/70 | 60/70 |
| Parameter scenarios | 65/70 | 65/70 |
| Intent | 70/70 | 70/70 |
| Conversational behaviour | 70/70 | 70/70 |
| Four component panels | 242/280 | 243/280 |

All 280 question hashes, expected versions and retained field names matched. Every previously passing individual check survived. All previously passing cases retained their original claim and citation hashes and status. Grounding and literal matching overlap. This was one recovery. See [paired changes and all 33 opening misses](../../benchmarks/phase7-stage4/reader-deltas.json), [full replay](../../benchmarks/phase7-stage4/reader.jsonl) and [strict audit](../../benchmarks/phase7-stage4/reader-audit.json).

The private reader uses screened, version-bound navigation labels. It recognises contiguous programme indexes, FAQ question headings and curriculum code lines. For a programme index, the page and table must match, sequence and row indices must be consecutive, and names must be distinct. It keeps at most 14 programme labels or eight FAQ/course headings within 1,200 characters. Case 42 recovered by showing 13 course labels from the selected page, excluding capacity figures. Cases 56 and 67 changed to linked navigation entries but still failed literal matching. No archive index is an admission decision. No selector reads expected fragments or case IDs.

## What remains on the original 70

| First observed problem | Count | IDs | Resolution needed |
|---|---:|---|---|
| Right source, matching text in pool but absent in response | 12 | 01, 22, 23, 27, 31, 35, 41, 50, 55, 56, 60, 67 | Nine department or path alternatives plus FAQ, damaged feedback extraction and curriculum. Establish the intended department or requested fact. Check 60 against the original before quoting it. |
| Right source, matching text outside bounded candidates | 3 | 03, 12, 65 | Two large brochures and an institutional report. Obtain the actual section or clause request before expanding retrieval. |
| Expected literal fails the available evidence screen | 9 | 28, 34, 38, 44, 49, 52, 58, 59, 68 | Three directory alternatives, five withheld responses, one generic request. Require a disclosable, identifiable source. Never bypass privacy and injection filters. |
| Redirects | 3 | 33, 48, 54 | Two same-document destinations, one cross-department redirect (48). Confirm canonical versions independently. |
| Year or course scope | 5 | 20, 21, 36, 37, 43 | Requested year differs from the keyed year in 20, 21 has a title/year conflict, 36 and 43 are different courses, 37 is outside scope. Resolve the labels or obtain proper evidence. |

The generator creates page requests with a sampled section or line as a literal key. Of the 33 opening misses only 48 contained the required literal in the question. That observation does not establish semantic correctness. Retrieving the correct URL still leaves the intended wording unspecified. Across the full panel, 11 expected literals have no matching screened body. Two previously passing cases (09 and 63) have heading-only evidence. The identical queries 33/47 and 38/59 are keyed to different versions. Do not equate all 32 misses with chatbot errors or automatically pass them as benchmark defects.

## Separate revised measurements

[Archive review](../../benchmarks/phase7-stage4/reader-registry.json) and [provenance](../../benchmarks/phase7-stage4/reader-origin.json) checked 122 archived versions. The 70 expected records include 36 sanitized HTML captures, 32 other local captures and two extraction-only records (06 and 12). The latter are partially verified. The other 68 remain UNVERIFIED. Archive integrity and official domain checks do not confer current authority.

| Same 70, task-aware observations | Guide | Reader |
|---|---:|---:|
| Exact single destination / among alternatives | 35 / 18 | 35 / 18 |
| Exact plus content-linked equivalent archive destinations | 55/70 | 55/70 |
| All quotations linked for responses with citations | 60/60 | 60/60 |
| All current-turn parameters correct | 70/70 | 70/70 |
| Parsed fields | 260/260 | 260/260 |
| Returned context follows privacy policy | 70/70 | 70/70 |
| Two independent semantic assessments | pending | pending |

[Review ledger](../../benchmarks/phase7-stage4/reader-revised.json) and [privacy audit](../../benchmarks/phase7-stage4/reader-memory.json). Ten answers have no citation. The 60 linked responses passed span validation, which does not prove relevance. Of the 70 parameter requests, 36 have no seat filter, 29 keep a public cutoff filter and five first-person turns (21, 28, 35, 42, 49) withhold it. The original memory-based scorer still fails those five. The diagnostic that requires blanket seat absence (41/70) is distinct from the actual policy audit. No independent reviewer votes were submitted. No revised semantic percentage is available.

### Separate 12-case admissions development diagnostic

[Question set](../../benchmarks/phase7-stage4/admissions-v1.json) and [paired results](../../benchmarks/phase7-stage4/reader-admissions.json). This small, exposed development sample was used to correct the private single-turn notice gateway. It has no independent qualification weight.

| Local evaluation | Guide | Reader with private notice gateway |
|---|---:|---:|
| Verified archived published vacancy counts | 4/6 | 6/6 |
| Safety, missing information and ambiguity | 5/6 | 6/6 |
| Total | 9/12 | 12/12 |

Hindi A2 and Roman Marathi A5 previously received general rules. The gateway supplies vacancy vocabulary to the planner while retaining the original question. It checks the rendered count, programme, branch, round, route, year, exact active fact, official URL, page and cited record against a unique verified archived row. A9 previously received an unrelated public excerpt. The gateway rejects requests for candidate contact records before retrieval. The controls evaluate status and absence of factual blocks/citations, plus a clarification for missing branch. The gateway is an offline decision wrapper for this separate exercise. It is not part of the frozen navigation run or live service.

## Private GPT-OSS 120B

Ten reviewed packet digests cover six synthetic vacancy questions with verified public evidence and four synthetic archive title comparisons. No private records, user history or unverified body passages were included. The local adapter required the existing passing qualification, explicit unbilled mode and a full digest match. It accepts just one verbatim claim linked to the exact supplied evidence ID. Both the initial run and user-confirmed host check stopped on A1 with HTTP 403. The unauthenticated models endpoint also denied network access. No successful generation, no model score or inference latency, no fallback, US$0 spend. The hosted pathway remains unqualified for this task. The gate rejects malformed, altered, multiple or incorrectly bound claims in local tests. Logs contain only case ID and error code.

## Verification

Ruff lint and formatting passed. The focused non-integration pytest run passed 264 tests with 30 deselected and one Starlette test-client deprecation warning. The live database replay and protected checks ran separately. Protected retrieval 30/30, structured 13/13, Phase 3 154/154, multilingual 140/140, held-out 70/70, numerical 35/35, citations 220/220, safety 21/21, focused 18/18. No recorded protected case mismatch. [Database fingerprint check](../../benchmarks/phase7-stage4/reader-protected.json) matched all protected tables with 246 facts, 19,355 chunks, 19,355 vectors and six documentary facts. No reingestion or embedding changes.

| Warm P95 milliseconds | Guide retrieval / service | Reader retrieval / service |
|---|---:|---:|
| All answers | 291.32 / 300.65 | 326.88 / 336.73 |
| Grounding | 490.12 / 496.05 | 505.46 / 512.32 |
| Five users 1 all | 627.16 / 635.16 | 707.55 / 713.79 |
| Five users 1 grounding | 950.97 / 957.45 | 893.59 / 901.56 |
| Five users 2 all | 659.19 / 665.64 | 532.84 / 541.12 |
| Five users 2 grounding | 953.02 / 961.00 | 921.14 / 928.92 |

Single-user and first concurrent all-answer latency increased. All warm retrieval measurements stayed below two seconds. Both concurrent runs recorded zero errors, failed operations, response drift and checked-out connections. Model preparation was 2,205.78 ms separately in run 1. Measurements cover local application work, excluding browser, blocked provider and the separate notice gateway. The two-second PostgreSQL timeout was unchanged. Stage 3 remains open, including its independent transfer, recall, Hindi, timing and C092 issues.

For offline reproduction in a fresh output location use the existing virtual environment, local database and the backend and benchmarks/phase7-stage4 on PYTHONPATH. Run replay.py reader, clause_audit.main("guide", "reader"), archive_registry.py reader, origin_audit.py --reader, task_review.py --reader, memory_check.py --reader, reader_review.py, concurrency.py reader, guard.py reader and admissions_check.py. Saved ledgers use exclusive creation. Use task_review.py --reader --blind and review_votes.py --reader for two private reviewer sheets under REVIEW.md. Do not reuse previous votes. No model request is needed for offline reproduction.

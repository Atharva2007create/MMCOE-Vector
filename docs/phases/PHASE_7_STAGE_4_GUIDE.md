# Phase 7 Stage 4 — Five-metric private remediation

**Open.** Starting point cf27a5c, clean master synchronized with GitHub. Only the private Stage 4 candidate and offline verification tools changed. Public responses, the strict scorer, frozen expectations, official evidence, database, provider and privacy code are unchanged. No hosted inference or Stage 5 work.

## Original frozen scorecard

| Metric | Opening | Public activity indexes | Course guide |
|---|---:|---:|---:|
| Grounding | 36/70 | 36/70 | 37/70 |
| Literal claim | 36/70 | 36/70 | 37/70 |
| Supporting source | 53/70 | 53/70 | 53/70 |
| Expected status | 57/70 | 60/70 | 60/70 |
| Parameter scenarios | 65/70 | 65/70 | 65/70 |

Grounding and literal overlap. One additional full case passed, bringing the four original component panels to 242/280. Intent and conversation remained 70/70 each. The four changed responses are [listed by ID](../../benchmarks/phase7-stage4/guide-deltas.json). No previously passing check, full case, citation or claim in a passing case regressed. All three snapshots used the same IDs, question hashes, required sources and retained field names.

## Why the answers changed

- 28 and 34 went from clarification to a partial response, and 44 went from unavailable to a partial response. A narrow fallback recognises a navigation request with one named activity and year. It searches at most twelve department entries, checks the official direct URL, year, scope and screening, and quotes only a matching public year heading. It names the department as an option and asks which one is intended. It does not supply the linked student report. Hindi sentence punctuation is handled. The underlying original file remains blocked. A status pass does not prove that the link is the one the user wanted.
- 07 now includes the document's course index and page numbers. It previously showed a single row and snippets from other pages. The bounded index accepts a single table of 2–10 distinct code, description and numeric page entries within 1,050 characters. It keeps introductory context and emits nine linked entries here. It skips placeholder pages and rejects mixed versions, duplicate keys and ambiguous tables. Neither selector sees the expected answer.
- The generator in benchmarks/phase7h/run_components.py makes page-location queries, then uses a heading or the first seven words of a qualifying line from a sampled chunk. The strict scorer requires the matching text and version in a cited block. A request for a link does not identify an arbitrary line in the document. No answer padding, hash-order matching, private roster citations or grading exceptions were used.

## Separate diagnostic measurements

The original archive checks were repeated for 122 versions in the expected and emitted union. They reconcile manifests, official URLs, extraction hashes and retained originals. This is archive provenance, not new institutional verification. Of 70 expected records, 68 remain UNVERIFIED and 06 and 12 remain PARTIALLY_VERIFIED with extractions only. No active admission authority was conferred.

| Measurement | Before | After |
|---|---:|---:|
| Answers with linked quotations | 57/57 cited | 60/60 cited |
| Exact expected locations | 53/70 | 53/70 |
| Exact plus equivalent archived locations | 55/70 | 55/70 |
| Complete current-turn parsing | 70/70 | 70/70 |
| Expected fields | 260/260 | 260/260 |
| Independent semantic verdicts | pending | 70 pending |

Of the 53 exact locations, 35 were single destinations and 18 were among alternatives. 33 and 54 have equivalent archived department locations under the prior same-document rules. 48 is a cross-department redirect and remains excluded. The retained HTML for 28 links to the target URL. That does not prove the same file version. 34 and 44 give different possible departments, with no target URL match. These three answers receive zero additional exact-source or semantic credit. For 34 and 44 especially, a generic activity request cannot establish the intended department. Review usefulness before promotion.

The direct parser and the returned context were tested separately. The guide-revised ledger includes a stricter seat-absence measurement (seat_absent and privacy_aware, 41/70). It tests blanket deletion, which is not the application policy. The [actual policy audit](../../benchmarks/phase7-stage4/guide-memory.json) independently reran all 70 parameter requests. 36 had no seat, 29 retained only a permitted public cutoff filter and five withheld the seat for first-person queries. All 70 retained the expected non-seat fields, respected the privacy rule and passed the other checks. The five strict failures are 21, 28, 35, 42 and 49. The Marathi word मला triggers the first-person rule in the service. The frozen evaluator compares the returned context with the immediate query fields. No rule was relaxed.

## Remaining grounding misses

- Exact location present, target text absent from answer (13) — 01, 22, 23, 27, 31, 35, 41, 42, 50, 55, 56, 60, 67. These include department alternatives and unrequested body fragments. The OCR artifact in 60 remains excluded.
- Exact location present, target text absent from the bounded candidate pool (3) — 03, 12, 65. Specific page or clause intent is missing.
- Expected version absent but status matched (7) — 20 requests a different year, 28, 34 and 44 receive public alternatives, 33, 48 and 54 have redirects.
- Both version and status failed (10) — 21 title/year conflict, 36 and 43 different course, 37 excluded course, 38, 49, 52, 58 and 59 lack a safe body, 68 generic link text without an identifiable resource. Duplicate pairs 33/47 and 38/59 retain conflicting version labels. All 11 body-screening exclusions remain in effect.

Independent semantic credit stays pending by instruction. Original span verification does not evaluate relevance, completeness or translation. No new independent panel was available. The exposed results alone do not qualify the selector for promotion.

## Regression and performance

248 tests passed, 30 deselected under the non-integration pytest selection, one Starlette deprecation warning. Ruff passed. Live PostgreSQL replays and protected harness completed separately. Phase 2 retrieval 30/30 and exact 13/13, Phase 3 154/154, multilingual 140/140, held-out 70/70, numerical 35/35, citation 220/220, safety 21/21 and focused 18/18. All stored table fingerprints matched, with 246 facts, 19,355 chunks, 19,355 vectors and six documentary facts. No individual protected score changed.

| Warm P95 in ms | Opening retrieval / service | Final retrieval / service |
|---|---:|---:|
| Single all answers | 339.77 / 354.75 | 291.32 / 300.65 |
| Single grounding | 494.85 / 500.38 | 490.12 / 496.05 |
| Five users 1 all answers | 732.46 / 741.57 | 627.16 / 635.16 |
| Five users 1 grounding | 1014.49 / 1021.33 | 950.97 / 957.45 |
| Five users 2 all answers | 1029.06 / 1036.33 | 659.19 / 665.64 |
| Five users 2 grounding | 1438.11 / 1447.35 | 953.02 / 961.00 |

Both five-user runs recorded zero errors, failed operations, response drift and outstanding connections. PostgreSQL statement timeout remained 2 seconds. Cold model preparation was 2351.94 ms separately. These are application timings, not browser measurements. The initial memory review lacked trace initialisation. It was corrected and rerun successfully.

## Reproduction

Use the pinned local environment with backend and benchmarks/phase7-stage4 on PYTHONPATH and fresh result paths. Run replay.py separately with indexes and guide, clause_audit.main with lineage and the respective label, archive_registry.py for each, then concurrency.py guide and guard.py guide. Use origin_audit.py --guide, task_review.py --guide, guide_checks.py and memory_check.py for the separate diagnostics. For independent review use task_review.py --guide --blind and review_votes.py --guide with private sheets under REVIEW.md. No previous build votes were imported.

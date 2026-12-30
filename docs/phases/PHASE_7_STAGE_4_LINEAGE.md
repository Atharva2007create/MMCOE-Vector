# Phase 7 Stage 4 — Archive verification and automated review

**Open.** Local private benchmark only, starting at 3dca261. No public application, database, model, privacy, fixture, grading or threshold changes. No external inference. No Stage 5.

## Collection verification before changes

[Origin audit](../../benchmarks/phase7-stage4/origin-audit.json) reconciled the 121 active versions in the expected/cited union with original collection manifests. Checks include resource and artifact identity, original and final official URLs, archived HTTP success, extraction provenance, stored files and SHA-256 checks against recorded digests. The expected 70 have 36 retained sanitized HTML files, 32 local files and two extractions only (06 and 12). Those two have no retained original file for independent byte comparison. No new live site crawl or official sign-off occurred. This verifies local provenance, not the truth, currency or programme applicability of an admissions claim. The 68 UNVERIFIED and two PARTIALLY_VERIFIED expectations remain unchanged.

The two pairs 33/47 and 38/59 ask identical questions with different required versions. Cases 09, 28, 34, 38, 44, 49, 52, 58, 59, 63 and 68 lack an eligible full body matching the target. 09 and 63 retain previously checked heading-only passes. Do not export the remaining private text. No new blind assessments exist. Older reviews use a different build and cannot be transferred as independent passes.

## Strict scorecard

| Frozen metric | Opening | Dated example trial | Final |
|---|---:|---:|---:|
| Grounding | 36/70 | 36/70 | 36/70 |
| Literal claim | 36/70 | 36/70 | 36/70 |
| Exact source | 53/70 | 53/70 | 53/70 |
| Expected status | 57/70 | 57/70 | 57/70 |
| Parameter scenarios | 65/70 | 65/70 | 65/70 |
| Intent | 70/70 | 70/70 | 70/70 |
| Conversation | 70/70 | 70/70 | 70/70 |
| Distinct scenarios | 241/280 | 241/280 | 241/280 |

The contextual trial looked for a compact dated example to disambiguate activity pages. It produced no gains and was removed. Its outcome files remain for comparison. Final candidate lineage checked the same 280 questions and versions. No case or check gained or regressed. The same response statuses, retained field names, claim hashes and citations were observed. The internal clarification request for 28 and 34 narrows the missing field to department or programme. Existing localisation still renders generic guidance. All 68 distinct rendered review packets match the previous hashes, so no user-visible improvement or status credit is claimed.

## Revised automated measurements

The private navigator now tracks alternate archival paths only for matching direct MMCOE destinations. It restricts department paths and checks document identity, review status, year, title, active chunk and section/page/table/row in a bounded query. It does not add a second citation. The audit cross-checks the emitted chunk and direct version with collection provenance. This measures archived navigation, not semantic grounding.

- 53/70 exact sources plus two equivalent archived locations give 55/70. Cases 33 and 54 share the same extracted document, year, title, department path after normalization and actual cited evidence. Their original captures differ. 48 redirects MBA to Computer Engineering and is excluded despite identical extracted content. Reinterpreting the same destinations does not improve the chatbot's strict source score.
- 57/57 cited answers linked quotations. Thirteen responses lacked citations. No blanket semantic credit for a linked excerpt, a possible paraphrase or an abstention. Human decisions pending on 70/70. No revised semantic accuracy is available.
- Current-turn parameters are 70/70 and 260/260 fields. Cases 21, 28, 35, 42 and 49 withheld sensitive seat information from memory as required. The five strict retention mismatches remain.

## Remaining misses

For per-case positions see the [prior trace](../../benchmarks/phase7-stage4/precise-paths.json) and [final run](../../benchmarks/phase7-stage4/lineage.jsonl).

- 01, 07, 22, 23, 27, 31, 35, 41, 42, 50, 55, 56, 60, 67 had the target fragment in the captured pool but omitted it. 03, 12, 65 cited the source but did not retrieve the target fragment. The page-location prompts do not uniquely identify those fragments. These 17 require review of claim relevance, including whether any necessary fact was missing. No unrelated quotation was added to satisfy the scorer.
- 20 answers the requested year instead of the labelled edition. 33, 48, 54 have redirect differences described above.
- The 13 source and status failures are 21 (title/year conflict), 28 and 34 (multiple possible editions), 36 and 43 (different course), 37 (course scope), 38, 44, 49, 52, 58 and 59 (no disclosable body), 68 (generic link text without an identifiable resource). None is automatically adjudicated as correct.

## Performance

Inclusive local retrieval / service P95 in ms. Single all answers 339.77 / 354.75, grounding 494.85 / 500.38. Five users run 1 all answers 732.46 / 741.57 and grounding 1014.49 / 1021.33. Run 2 all answers 1029.06 / 1036.33 and grounding 1438.11 / 1447.35. The second run was slower than the previous 792.16 / 800.00 and 1151.35 / 1159.92. Both stayed under 2 seconds warm with no errors, failed operations, drift or outstanding connections. Cold model preparation took 2228.91 ms separately. PostgreSQL timeout remained 2 seconds.

## Protected checks

The selected pytest suite passed 219 tests with 30 deselected and one Starlette deprecation warning. Ruff passed. Phase 2 retrieval 30/30 and exact 13/13, Phase 3 154/154, multilingual 140/140, held-out 70/70, numbers 35/35, citations 220/220, safety 21/21 and focused 18/18. Fingerprints matched, including 246 structured facts, 19,355 chunks and 19,355 vectors. Six reviewed documentary facts present.

## Review workflow

Use the existing local benchmark environment. Run origin_audit.py on the precise baseline, replay.py lineage, clause_audit.main("precise","lineage"), archive_registry.py lineage, task_review.py --lineage, location_check.py, concurrency.py lineage and guard.py lineage with fresh output paths. The comparison uses the preserved contextual trial ledger. For blind review run task_review.py --lineage --blind locally. Record independent votes under the new review keys according to REVIEW.md. Use review_votes.py --lineage with two private CSV paths and an optional third adjudicator sheet. Keep sheets outside Git. No new independent evidence set was introduced.

Stage 3 remains separately open with its prior recall, Hindi, latency, C092 and transfer gaps. Stage 4 requires independent review, applicable verified evidence and outstanding quality gates before any promotion.

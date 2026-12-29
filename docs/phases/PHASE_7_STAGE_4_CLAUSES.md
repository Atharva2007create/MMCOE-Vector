# Phase 7 Stage 4 — Archive source resolution and clause extraction

Private evaluation from 5f3b43e. Stage 4 remains open. No changes to the public route, corpus, review flags, evaluation questions, expected answers or strict scorer. Hosted inference cost US$0.

## Paired evidence

The replay verifies the frozen scenario file against the original dataset digest. The post-run audit checks case IDs, question fingerprints and expected version fingerprints against scoped.jsonl. The first development replay (resolution.jsonl) scored 29/70 with 45 supporting sources. The final replay (clauses.jsonl) retained all original passes and all previously passing individual checks.

| Strict check | Scoped | Clauses |
|---|---:|---:|
| Required source | 37/70 | 51/70 |
| Literal claim and full grounding | 22/70 | 33/70 |
| Intent | 67/70 | 67/70 |
| Parameters | 65/70 | 65/70 |
| Behaviour | 70/70 | 70/70 |
| Four panels | 224/280 | 235/280 |
| Numeric | 91/91 | 91/91 |
| Citation references and source boundaries, each | 210/210 | 210/210 |

The private locator rechecks active source, URL, title, year and review status, applies scope and disclosure checks, and keeps the 16-row per-edition bound. It can show separately cited department options only for a shared title and heading without explicit department, route, year or programme constraints. Current-admission authority is never inferred from navigation. Distinct rows and opening context accompany mid-section excerpts with a 2,100-character excerpt budget. No benchmark labels enter selection.

Six single-edition recoveries (04, 08, 24, 39, 53, 69) and five multiple-option matches (02, 13, 14, 48, 54). The latter match the literal scorer but still require the user to choose the department. These are exposed development cases. No independent qualification or semantic credit.

## Remaining 37 cases

- 01, 07, 23, 25, 35, 42, 45, 50, 55, 56, 67 — expected text exists in the safe pool but was omitted from bounded previews. The generic locator questions do not identify the required row.
- 03, 11, 12, 36, 41, 43, 65 — required version cited but literal absent from the bounded safe pool. This does not establish absence in the original document.
- 05, 17, 22, 27, 28, 31, 33, 34, 47 — ambiguous versions, overlapping labels or excessive alternatives. 33 and 47 have identical requests with different expected versions.
- 38, 44, 49, 52, 58, 59 — no disclosable row on the selected path. 38 and 59 also have identical requests with different labels.
- 20, 37 — year or course conflict.
- 40, 68 — public scope guard declined.

All emitted grounding citation links matched active official evidence in the local provenance audit. Expected versions 06 and 12 are partially verified. All other 68 are unverified. No independent factual validation of these archives is claimed. Obtain official version review and ask for missing section, department or edition details before resolving further ambiguities. Do not infer admissions facts from archived excerpts.

## Regression and performance

Phase 2 validation 30/30 and exact 13/13. Phase 3 154/154. Phase 4 140/140 and held-out 70/70, numbers 35/35, citations 220/220, safety 21/21. Focused 18/18. Table fingerprints match, including 246 facts and 19,355 chunks and vectors. Six verified documentary facts counted. Private tests 32 passed.

| P95 ms | Retrieval | Service |
|---|---:|---:|
| Prior 210 answers | 82.76 | 90.10 |
| Final 210 answers | 160.06 | 170.11 |
| Prior grounding | 125.32 | 137.98 |
| Final grounding | 574.06 | 585.37 |
| Five workers 1 / grounding | 342.52 / 726.93 | 351.24 / 734.21 |
| Five workers 2 / grounding | 312.34 / 704.95 | 323.38 / 714.81 |

Single-worker latency increased. Both five-worker runs showed zero errors, execution failures, score drift or outstanding connections. These in-process measurements exclude the 70 intent-only probes. PostgreSQL statement timeout remained 2s.

Run replay.py clauses, guard.py clauses, concurrency.py clauses and clause_audit.py in benchmarks/phase7-stage4 with backend and this benchmark directory on PYTHONPATH, using a clean output directory in a separate checkout. Existing result paths are exclusive-create. Run pytest on the Stage 4 directory. The redacted clauses-audit.json maps every case to its source review status and outcome.

Stage 3 remains open for engineering document recall 66/70, two Hindi panels 8/10 each, P95 2.401/2.460/2.408 seconds, C092 135/136 and independent verified transfer. No selector promotion or Stage 5 work.

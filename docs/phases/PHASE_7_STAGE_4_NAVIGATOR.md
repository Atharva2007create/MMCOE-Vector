# Phase 7 Stage 4 — Private archive navigator

Development evidence from 0af5202 on the four exposed panels. Stage 3 and Stage 4 remain open. No public changes, hosted inference, model downloads, re-encoding of stored passages, review-status updates or Stage 5 work.

## Scorecard 1 — Frozen strict evaluation

| Measure | Opening | Final |
|---|---:|---:|
| Grounding | 36/70 | 38/70 |
| Supporting source | 53/70 | 55/70 |
| Intent | 67/70 | 67/70 |
| Parameters | 65/70 | 65/70 |
| Behaviour | 70/70 | 70/70 |
| Four panels | 238/280 | 240/280 |

The scorer, labels and fixtures remain unchanged. Paired IDs, query hashes and expected version hashes match. No previously passing individual check was lost in the selected run. The first local candidate (navigator.jsonl) reached 38 strict passes but lost the supporting source on 41 after a joined excerpt failed disclosure. The second (scoped_nav.jsonl) restricts the fallback to a complete, independently screened line in the same safe preview. Case 43 gained a semantic excerpt. Case 45 matched a cited resource title among several choices. Neither is proof of current admissions authority.

## Scorecard 2 — Semantic grounding and evidence support

On a separate replay of both versions, cards.py required rendered source-block hashes and citation references to match the original runs. It read active evidence rows from PostgreSQL and checked row ID, official host and redirect, title, page, section and the exact ordered quotation spans, allowing only whitespace normalization and explicit ellipses.

| Evidence screen | Opening | Final |
|---|---:|---:|
| All original quotations linked | 53/53 cited responses | 55/55 cited responses |
| Panel coverage | 53/70 | 55/70 |
| No citation to assess | 17 | 15 |
| Independent semantic adjudication | pending | pending |

This is a conservative extractive support check. It does not independently judge translations, completeness, omitted context, intended meaning, or whether a quotation answers the user's underlying need. No semantic pass was added to the strict result. No independent reviewer labels or qualified semantic gold set were supplied.

## Scorecard 3 — Navigation task completion

All 70 questions are page-location requests. The task proxy requires the expected official version, acceptable status, valid citation references, source boundary, language and form. A unique result requires exactly one URL. Alternatives are reported separately. No credit was inferred for abstentions.

| Outcome | Opening | Final |
|---|---:|---:|
| Single expected link | 38 | 38 |
| Expected link among options | 15 | 17 |
| Clarification | 8 | 6 |
| Information unavailable | 8 | 8 |
| Out of scope | 1 | 1 |

30 of the 38 final strict passes gave a single expected link. Eight were options. Eight additional single-link results failed strict grounding. Cases 33 and 47 gained source coverage through labelled paths but remain unresolved for unique selection. These are archived links, with no live usability check.

## Workstreams and limits

- **4A.** Recomputed provenance in memory and compared with the saved ledger. All 70 expected versions had official URLs, matching extraction hashes and stored literal text. 68 retained raw objects matched their content-addressed names. 06 and 12 have no raw path. They remain partially verified and 68 others unverified. Only 9 questions include the literal. Identical prompts 33/47 and 38/59 request different version labels. Independent review is still required.
- **4B.** The existing active registry now supports a bounded alternative-path resolver for explicitly named sections under the same title and year. Exact branch applicability still applies. No programme, route, year or review state is inferred from another document.
- **4C.** After the safe primary read, search only the applicable active edition and section. Above 512 matching rows, skip the semantic supplement. Screen returned rows and excerpts again. Restricted records stay blocked. No unreviewed aggregates or personal summaries are created.
- **4D.** Encode only the local request with pinned E5-small. Rank up to 12 within-edition chunks by cosine similarity and query coverage. Retain at most one novel, supported extra clause within the existing budget. Ten queries gained a supplemental excerpt. The scores describe the integrated candidate, not a model comparison. No hosted calls or independent NLI judge.
- **4E.** Require ordered quotation support before release. Preserve literal scoring separately from the post-run citation audit and navigation outcomes. See navigation-cards.json and scoped_nav-audit.json for the redacted per-case results.

## Remaining strict misses

| Cause | IDs |
|---|---|
| 14 literal omitted from the response | 01, 07, 22, 23, 33, 35, 36, 41, 42, 47, 50, 55, 56, 67 |
| 3 absent from the traced eligible pool | 03, 12, 65 |
| 6 ambiguous versions | 05, 17, 27, 28, 31, 34 |
| 6 no disclosable row | 38, 44, 49, 52, 58, 59 |
| 2 year or course conflicts | 20, 37 |
| 1 out of scope | 68 |

The traced pool is the material passed to the renderer, not every row scored by PostgreSQL. Further adjudication needs a reviewer to identify which section or row the user could reasonably request, acceptable alternative versions, justified clarifications and non-disclosable labels. No production promotion.

## Regression evidence

Phase 2 retrieval 30/30 and exact 13/13. Phase 3 154/154. Phase 4 140/140, held-out 70/70, numerical 35/35, citations 220/220, safety 21/21, focused 18/18. Private suite 41 passed. Database fingerprints matched, including 246 facts and 19,355 chunks and vectors. Six reviewed documentary facts retained.

Single-worker retrieval/service P95 (ms) rose from 758.72/766.77 to 819.78/829.42 for grounding and from 255.63/277.27 to 345.34/359.37 for all 210 responses. Two individual retrievals exceeded two seconds (03 at 3565.66 ms including initial model setup and 06 at 2732.82 ms). PostgreSQL statement timeout remains 2s.

Five-worker runs recorded zero errors, failures, result drift or outstanding connections. Retrieval/service P95 (ms) was 861.35/875.93 and 531.34/543.00 overall, 1700.27/1719.46 and 1178.64/1190.86 for grounding. Hybrid subset P95 (two observations each) was 3198.24 and 1920.57 ms. These are local in-process timings.

For reproduction use the existing data, backend and benchmarks/phase7-stage4 on PYTHONPATH. In the Stage 4 benchmark directory run replay.py navigator and replay.py scoped_nav, then guard.py scoped_nav, concurrency.py scoped_nav, clause_audit.main("verified","scoped_nav") and cards.py. Use a separate checkout with empty output slots. Run pytest and Ruff on the benchmark directory. Outputs are exclusive-create.

Stage 3 carry-forward remains engineering document Recall@30 66/70, two native Hindi sets 8/10, P95 2.401/2.460/2.408 seconds, C092 135/136 and independent transfer verification. Stage 5 has not started.

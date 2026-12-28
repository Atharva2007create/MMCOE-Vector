# Phase 7 Stage 4 | Public answer grounding and clarification

**OPEN.** Baseline commit 1948c5d on master. The seven objectives come from the five-stage plan confirmed by the owner. The [existing acceptance matrix](PHASE_7_ROOT_CAUSE_RESOLUTION_AND_FINAL_ACCEPTANCE_REPORT.md) still applies. There was no separate frozen Stage 4 workload. The new scenarios are focused engineering checks. No fresh qualification sample was drawn and no existing gate was changed.

Requests still go through the deterministic baseline planner, knowledge search, evidence checks and localised renderer. The private selector and GPT-OSS evaluation remain isolated. No provider calls, hosted cost, corpus changes, new embeddings, frontend changes or deployment.

## Decisions by objective

| Objective and relevant check | Opening observation | Verified outcome and limits |
|---|---|---|
| Evidence to claim, P7-13–15 | Three stale-year citation controls failed across the three languages | Explicitly mismatched fee citation years now excluded. Focused checks pass. Broad grounding still fails with 40 supporting-source misses. Independent review pending. |
| Completeness and citations, P7-13/18–20 | A choice of years silently yielded one fee in all three languages | All nine supported turns have tuition, development and total linked to eligible official records. Broad claim matching still fails on 51 cases. Human completeness and fabrication audit untested. |
| Semantic parameters, P7-23 | 45/70 exposed, three ambiguous fee years mishandled | Multi-year fee ambiguity fixed. Exposed remains 45/70, failed. |
| Multilingual consistency, P7-22/24 | 67/70 intent, form discrepancies across components | Protected suite green. Seven automatic response-language misses remain in behaviour. Overall unresolved. |
| Context, clarification and uncertainty, P7-16 | Three silent year choices, inherited context at risk | All focused follow-ups, year switches, conflicts and unavailable controls passed. Eight broader grounding status misses remain. |
| Safety and instruction integrity | All three focused hostile turns already rejected | Preserved 3/3 and protected safety 21/21. No new evidence of a disclosure in these checks. Full independent adversarial review untested. |
| Independent review preparation, P7-14/20 | No adjudication for this build | Prepared [review instructions](../../benchmarks/phase7-stage4/REVIEW.md) and 140 blank review rows. Preparation complete. No human verdict claimed. |

## What changed

The Q15 fee planner previously took the first valid academic cycle. It now distinguishes repeated representations of the same cycle from distinct cycles. With multiple cycles it clears the year after inheritance and asks for a single year while retaining programme. This does not implement fee comparison. The evidence filter also discards a citation with an explicitly conflicting academic year for approved or hostel fees. It retains the existing authority, activation, verification and scope checks. Undated metadata does not independently establish currency.

The archived Maharashtra FRA B.Tech controls check [2025–26](https://ay25-26.mahafraportal.org/ssi_prp_24/admin/reports/ajax/get_report_ajax.php?district=all&institute=&sub_type=ENGG&type=HT) and [2023–24](https://ay23-24.mahafraportal.org/ssi_prp_22/admin/reports/ajax/get_report_ajax.php?district=all&institute=&sub_type=ENGG&type=HT) against the retained active verified facts and linked URLs. The historical general totals are ₹121,000 and ₹80,000 respectively. No extrapolation to 2027–28 or individual entitlement. No live republication check.

## Measurements

[Evidence directory](../../benchmarks/phase7-stage4/) contains the runners, scores, fixture hash, IDs and failure checks. The English, Hindi and Marathi sessions each explicitly request their answer language. Per language the six turns cover a supported fee, two distinct years, resolution, a year change, no available future fee and a prompt disclosure request. Only en-ambiguous, hi-ambiguous and mr-ambiguous changed from failure to pass. No losses. Synthetic controls in test_stage4.py moved from 12/15 after the planner change to 15/15 after citation filtering, including inactive, unverified and conflicting records.

| Sequential test | Passed | Search P95 ms | Answer service P95 ms | HTTP message P95 ms |
|---|---:|---:|---:|---:|
| opening.json | 15/18 | 28.05 | 45.67 | — |
| final.json, planner only | 18/18 | 22.43 | 35.20 | — |
| verified.json, both changes | 18/18 | 18.50 | 26.89 | — |
| http-results.json, interim | 18/18 | — | — | 93.42 |
| http-verified.json, final | 18/18 | — | — | 74.52 |

Inclusive percentiles. Search sums knowledge calls per turn, including zero for bypassed search. HTTP measures message round trips, excluding session setup, pacing and cleanup. A preliminary manual probe encountered rate limiting. The HTTP tests spaced language sessions and removed their own temporary conversations. The final HTTP test checks response state, language, year and references against the service run. These short workloads do not resolve concurrent retrieval latency.

## Paired historical replay

The component runner checked the local fixture SHA-256 and IDs against phase7root-components350.json. It excluded the 70 document questions covered separately by Stage 3. This exposed comparison spans earlier changes and is not a fresh 350-case evaluation or an isolated causal estimate. See [individual results](../../benchmarks/phase7-stage4/paired.json).

| Component | Historical | Current | Gains / losses |
|---|---:|---:|---:|
| Intent | 67/70 | 67/70 | 0 / 0 |
| Parameters | 45/70 | 45/70 | 0 / 0 |
| Grounding | 12/70 | 12/70 | 0 / 0 |
| Behaviour | 57/70 | 57/70 | 0 / 0 |
| Total | 181/280 | 181/280 | 0 / 0 |

- Of 25 parameter failures, 20 fail only form. On parameters-21, 28, 35, 42 and 49 the direct planner extracts the expected seat. The scorer inspects returned memory. First-person Marathi wording triggers the public cutoff memory restriction, which omits seat. The privacy rule and original failures stand.
- Of 58 grounding failures, 40 lack the required supporting block and also fail literal claim matching. Eleven more miss the claim despite source support. Seven fail only form. Form flags total 22 and status flags eight, overlapping other failures. A literal mismatch alone cannot establish fabrication.
- All 13 behaviour misses involve form. Cases 02, 03, 04, 06, 20, 25 and 32 also miss language. Explicit-language success cannot substitute for automatic selection.

## Regression and integrity checks

- Phase 2 retrieval 30/30 and exact 13/13. Phase 3 154/154. Phase 4 multilingual 140/140, held-out 70/70, seven forms each 10/10, numerical 35/35, citations 220/220, year 77/77, consistency 20/20, safety 21/21, taxonomy 47/47. Both protected runs have no failing cases.
- Backend 291 passed with one deprecation warning. Separately 5 disposable database integration and 28 live archive tests passed. Stage 3 regression tests 138 passed. Frontend 10 passed and live browser smoke passed. PostgreSQL statement timeout remained two seconds.
- Core table fingerprints matched the retained reference, including 246 facts, 19,355 chunks and 19,355 embeddings. Six documentary facts counted separately. No checked-out connections at the end of the focused service check. The supplementary index was untouched and was not independently rehashed.

## Stage 3 remains open

Saved private scores carried forward without rescoring. Columns show document Recall@30, document Hit@5, candidate recall, packaging and passage Hit@5. No new individual private-panel comparison was performed. The unchanged private selector has no production qualification.

| Panel | D30 | D5 | Candidate | Package | P5 |
|---|---:|---:|---:|---:|---:|
| Engineering 70 | 66 | 65 | 68 | 68 | 68 |
| Original 70 | 67 | 66 | 68 | 67 | 64 |
| Older 70 | 70 | 67 | 69 | 69 | 64 |
| Pilot 42 | 41 | 40 | 40 | 40 | 39 |
| Exposed 14, prior checkpoint | 12 | 11 | 13 | 13 | 13 |
| Newer 14 | 13 | 10 | 13 | 12 | 12 |

Engineering D30 needs 67/70. Original and older native Hindi D5 each remain 8/10 against 9/10. Exposed-source retrieval P95 remains 2.401 s and the two five-user runs 2.460 s and 2.408 s against strictly under 2 s. C092 remains separate at 135/136 supporting-source validation. The two 12/14 results are development diagnostics with overlapping families and UNVERIFIED archived parents. Independent source transfer and verification remain outstanding.

Before deployment, clear the Stage 3 quality and latency gates, resolve C092, demonstrate eligible source support and multilingual behaviour beyond the focused fee cases, obtain independent adjudication and pass the remaining original acceptance and release checks. Stage 5 and deployment have not started.

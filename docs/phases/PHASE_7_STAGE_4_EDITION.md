# Phase 7 Stage 4 — Edition and redirect safeguards

Private experiment from e037290, using the unchanged development fixture and scorer. The public route and existing scoped_nav selection are unchanged. No hosted API calls, new model, database writes, knowledge ingestion or Stage 5 work. The edition_final candidate is not promoted. It fails the prior-score preservation requirement.

## Paired frozen results

| Check | scoped_nav | edition_final |
|---|---:|---:|
| Strict grounding | 38/70 | 33/70 |
| Required URL and version | 55/70 | 49/70 |
| Acceptable status | 55/70 | 53/70 |
| Grounding citation references, source boundary, form and language, each | 70/70 | 70/70 |
| Intent | 67/70 | 67/70 |
| Parameter scenarios | 65/70 | 65/70 |
| Behaviour | 70/70 | 70/70 |
| Combined | 240/280 | 235/280 |

The opening fixture digest, case IDs, question hashes and expected versions were preserved. The initial experiment (edition.jsonl) wrongly blocked the general technical brochure in 12 due to a pharmacy entry in its contents. The final classifier checks subject wording in the cover or filename. Case 12 regained its original source. There are no new full-case losses outside the five flagged passes.

## Seven targeted checks

These are explicit checks on known defects, separate from the strict scorer. edition_checks.py replays the seven questions, matches response hashes, and validates the cited quotation spans against active official evidence. All seven passed. No credit was added to the frozen scores.

| Case | Observation | Correction and remaining scoring conflict |
|---|---|---|
| 20 | Request for 2024–25 DSE returned unavailable. | Title, filename and page-one cycle agree on a different active manual. It now returns that manual and the 2024–25 line. The benchmark expects the 2025–26 file. |
| 21 | A 2022 title linked to 2025 material. | Requests clarification and withholds the contradictory brochure. The benchmark requires its 2025 text. |
| 36 | Generic clarification title returned nursing admissions. | Requests programme clarification. No nursing citation. The former source match is lost. |
| 43 | Generic document title returned agriculture CET guidance. | Requests programme clarification. The benchmark requires the agriculture source and text. |
| 48 | An MBA-labelled link went to Computer Engineering. | Lists four distinct departmental destinations without an MBA claim. The benchmark requires the redirecting MBA path. |
| 54 | Two club URLs led to the same page. | One direct club URL. The benchmark requires its alias. |
| 60 | Feedback form included OCR fragments. | Restrict preview to a screened printed form heading without respondent fields. The benchmark expects a spurious leading character. |

Secondary effect in 33: the official destination remains in the answer but its duplicate alias is removed. A read-only comparison of cited versions with the recorded final URLs confirmed exact destination equivalence for 33, 48 and 54. Those three alias changes plus 21, 36 and 43 explain all six source losses. Cases 21, 43, 48, 54 and 60 explain all five full grounding losses. No passing scores were relabelled.

## Limits

These checks establish behaviour on retained archives, not live web availability. Redirect decisions depend on recorded destinations and active versions. Subject and year guards use conservative text patterns. Human review remains necessary for contradictory metadata, historical applicability and source approval. The previous 68 unverified and two partially verified expected versions retain their status. Privacy checks, official-source controls and the two-second statement timeout remain in force.

## Reproduction

With the local database and pinned model, put backend and benchmarks/phase7-stage4 on PYTHONPATH. Run replay.py edition_final, edition_checks.py, guard.py edition_final, concurrency.py edition_final and clause_audit.main("scoped_nav","edition_final") in the private benchmark directory. Use a separate checkout without existing result files. The benchmark writers use exclusive creation. The retained edition.jsonl is the pre-correction diagnostic only.

Private Stage 4 tests passed 46/46. Ruff passed. Single-worker grounding retrieval/service P95 moved from 819.78/829.42 ms to 677.25/685.54 ms. All-answer retrieval/service P95 moved from 345.34/359.37 ms to 401.63/411.55 ms. These are local process measurements.

Protected Phase 2 retrieval 30/30 and exact 13/13. Phase 3 154/154. Phase 4 140/140 and 70/70 held out, numeric 35/35, citation 220/220, safety 21/21 and focused 18/18. Table fingerprints match, including 246 facts, 19,355 chunks and vectors, with six reviewed documentary facts counted separately.

Five-worker grounding retrieval/service P95 (ms) was 3032.36/3040.82 and 1579.33/1592.54 versus prior retrieval P95 1700.27 and 1178.64. The first run failed the <2s gate. Overall retrieval/service P95 was 835.88/865.30 and 902.57/923.84. Both runs had zero errors, drift, execution failures or lingering connections. The two-call hybrid subset exceeded 2s in both runs. The timings do not isolate the cause.

Stage 3 remains separately open for engineering document recall, two Hindi panels, latency, C092 and independent transfer. Stage 4 remains open.

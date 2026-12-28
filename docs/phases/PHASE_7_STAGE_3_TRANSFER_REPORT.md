# Phase 7 Stage 3 — Source transfer diagnostic

**Stage 3 remains open. Keep the selector private.** Both passage regressions recovered. The newer-source packaging regression remains. Neither diagnostic has a formal pass threshold. There was no public route, corpus, fixture, model or timeout change, and no hosted inference or API expenditure.

## Paired live results

Opening [Focus](../../benchmarks/phase7-stage3c/focus-panels.json) at ebdf644 versus [frozen transfer run](../../benchmarks/phase7-stage3c/transfer-results.json). Scores are counts. Each control panel's five opening counts were preserved. The last column compares inclusive retrieval P95 in milliseconds, including active local translation and ranking.

Panel | Doc R30 | Doc H5 | Pool | Package | Passage H5 | Passage H1 | P95 before → after
---|---:|---:|---:|---:|---:|---:|---:
Engineering 70 |66|65|68|68|68|21|1471.67 → 3054.41
Original 70 |67|66|68|67|64|39|1647.26 → 1747.79
Older 70 |70|67|69|69|64|50|1335.18 → 1528.21
Pilot 42 |41|40|40|40|39|32|1673.07 → 2310.53
Exposed 14 |12|11|13|10 → 13|7 → 13|3|1374.17 → 2400.87
Newer 14 |13|10|13|8 → 8|4 → 5|0|1389.29 → 1694.28

Earlier pre-regression diagnostic values were 8, 5 and 9 for exposed H5, newer H5 and newer packaging respectively. No document rank, candidate rank or recorded membership fingerprint changed across the 280 live comparisons. No control supporting rank changed. All seven gains landed at fifth. First-choice selection remains weak. Native Hindi/Marathi document H5 was 9/10 and 10/10 on engineering, 8/10 and 10/10 on both original and older, 6/6 each on pilot.

Source families overlap prior development. The newer versions were previously scored. This pass used them once after freezing, with no subsequent tuning. The newer diagnostic contains ten scholarship cases. Neither panel provides independent qualification. No additional verified active parent existed in the retained local passage snapshot for an untouched transfer check.

## Selection and development

The private selector considers at most the first 320 deduplicated eligible windows. It preserves document order and the first four passages. A single challenger can enter fifth based on section, source context and requested field shape. Lexical hints never set filters. Scheme candidates need a requested section and corroborating context. The package stays capped at 24. No new queries, external calls or embedding work. Permissions, programme, version, year and disclosure checks remain upstream and selected windows are rechecked.

The following are all changes to supporting ranks in development. Each variant used the same replay pools as its opening control. Against the historical live run the replay had two membership differences (question-options-native-hi and jee-correction-native-hi) with unchanged gate outcomes. The final decision uses live paired results.

- Field matching alone recovered nothing. craftsman-stipend-roman-hi and research-grant-roman-mr fell 5 → 6. mba-duration-mixed-mr fell 14 → 15.
- Section and subject hints recovered unused-04, 06, 09 and 11 at fifth. The same three control losses persisted.
- Removing repeated heading credit and reducing ambiguous monetary cues recovered all six exposed gains below. vjnt-renewal-mixed-mr and research-grant-roman-mr fell 5 → 6.
- Requiring an explicitly requested scheme section and distinguishing a year question from an incidental year retained all six gains with no control rank change. Frozen SHA-256 f8fc258ea13e3d207ca850ad8609277228d7a9de16fe4ea7c31f3b9877af6b64 covers transfer_selector.py and transfer_verify.py. The live driver checked all control panels before the newer diagnostic. No resampling after interruption.

## Every opening miss

The version column is the official archive version prefix. Each case ID resolves the exact clause, full version, URL and chunk at cases[id].expect.evidence[0] in [unused-probe](../../benchmarks/phase7-stage3c/unused-probe.json) or [clause-probe](../../benchmarks/phase7-stage3c/clause-probe.json). All 28 literal clauses matched their active archived chunks after whitespace normalization and URL/version comparison. All 28 parent rows are marked UNVERIFIED. A matching passage alone cannot authorize a current admission answer. No private passages reproduced.

Pool ranks precede reranking. A dash means absent. Stage attribution comes from saved ranks. Explanations of failed matching are interpretations of the traces and field rules.

Case | Version | Pool | Package rank before → after | Clause and explanation
---|---|---:|---|---
unused-02 |0db9b9cecac9|289|– → 5|Lab memory specification. No usable English view. Generation and memory units separated similar equipment lists.
unused-04 |57f01947fd6d|7|7 → 5|Club vision. Similar titles and a mission competed. Section and choice/path wording recovered this regression.
unused-06 |e501ce4ad591|7|7 → 5|Syllabus year. General curricula competed with the department calendar. Heading and year together distinguished the line.
unused-07 |d5597f04c606|–|– → –|Employer feedback rating options. The requested 2021–22 form exists but lacks required MMCOE verification. Correctly withheld before ranking.
unused-09 |ec8354197760|55|– → 5|Industry lecture duration. Native subject terms and a duration separated it from general course outlines.
unused-10 |effd4f4c52e5|10|10 → 5|Entrepreneurship vision. Generic page title and multiple vision sections. Subject terms broke the tie.
unused-11 |04037fe4f504|65|– → 5|Scholarship holder condition. Separate eligibility and scheme headings lost to navigation and benefit lists.
clause-01 |eb50cbd77060|36|– → –|E-scrutiny upload devices. Right document at rank 2, another clause from it in top five. Device wording lacked a strong field match, outside budget.
clause-02 |3d3a1190c2fc|218|– → –|IoT lab room. Only the alternate lane found it, with the document at 30. No room identifier boost, outside budget.
clause-04 |5e197f7173b3|10|10 → 10|Software/project lab room. Same version appeared above it. The room code did not distinguish the requested lab in the top five.
clause-05 |24577e436fc7|21|21 → 21|Monthly group rate pair. Table shorthand and Roman Marathi wording did not establish the requested benefit field.
clause-06 |2e99887e27db|6|6 → 5|Grade-specific scholarship minimum. Eligibility and percentage signals recovered the top-five regression.
clause-07 |335fc3e854e3|18|18 → 18|Junior college income exemption. Absence of a limit is qualitative. No amount or explicit eligibility cue promoted it.
clause-08 |3c86fc24ee5a|28|– → –|Minimum disability percentage. The percentage cue alone did not identify the eligibility section. Four places outside the budget. Earlier packaging loss remains.
clause-09 |59db949a2fd8|70|– → –|Board selection count. Overview row has no targeted section boost. Outside budget despite the document reaching fifth.
clause-11 |87cec0f0a44b|62|– → –|Eligible college types. Roman Hindi wording did not link the institution restriction to the eligibility section. Outside budget.
clause-12 |e6a13e2ce9a8|–|– → –|School marks minimum. Screened support exists but no retrieval lane found it, including sibling and extension paths. Ordering cannot recover a missing candidate.

No diagnostic miss was attributed to a privacy rejection. No verification guard was relaxed.

## Reliability and limits

Sequential 19/19 at 945.18 ms selector P95. Five-user A 19/19 at 2460.46 ms (previous 2522.74), B 19/19 at 2407.56 ms (previous 2012.76). Both exceed two seconds. Application control P95 was separately 26.876 and 24.156 seconds. Both controls passed all cases. No signature changes, selector errors, statement timeouts, connection failures, pool timeouts, retrieval deadlines or outstanding connections. This is a targeted 57-case check. The earlier 133-case workload was not repeated. Panel timing varied and these measurements cannot isolate causality.

Opening and closing database fingerprints matched. The original 246 facts, six reviewed documentary facts, 19,355 chunks and vectors and 18,953 supplementary representations were preserved. Zero automated privacy or source conflicts in 280 rows. All 43 historical flags passed review. The replay cycle passed 130 Stage 3 tests before the final restriction. The final focused suite passed 4/4, including year, version, disclosure and package checks. Ruff passed. Existing separate issues include C092 at 135/136, engineering Doc R30 66/70 and native Hindi 8/10 on both historical panels. No promotion or Stage 4.

Reproduction uses the existing Stage 3 runtime with OMP_WAIT_POLICY=PASSIVE and OMP_NUM_THREADS, MKL_NUM_THREADS and OPENBLAS_NUM_THREADS each set to 1. The transfer_verify.py driver resumes incomplete ledgers only. Inspect the saved results for this completed run.

# Phase 7 remediation report

Implementation checkpoint `3d894cd8588f52aaa3d14048e38d047d704df451`. The four implementation CI jobs passed. [GitHub Actions run 48836207745](https://github.com/Atharva2007create/MMCOE-Vector/actions/runs/48836207745)

## Baseline and evaluation

The previous assessment recorded 30 PASS, 16 FAIL and 2 BLOCKED. The original study retained 217/700 final passes, including 111/350 on its held-out split. The new baseline trace reproduced 217/700 on the original source revision. That benchmark has since informed the fixes, so scores on its former held-out questions are now exposed regression measurements. Its questions, labels, initial results and prior evaluation exports are preserved.

Each historical question still uses the original statuses, required intent, parameter fields, source anchor, numeric string, form and response-language checks. A second numeric measure uses decimal equivalence on evidence-linked typed values and retains the expected source and status checks. The added check treats Unicode digits and grouped text consistently while keeping currency, units and numeric fields distinct. It does not replace the historical numerator or denominator.

Every historical target source anchor resolved to an active archived citation URL. Some anchors were broad landing sections. The archived target can exist even when it does not support the specific claim, date or scope implied by the question. An alternative official rule can also be correct while failing the expected URL check. None of the original 420 answerable questions carried an explicit textual claim label. Their status-and-source match therefore measures expected evidence coverage. End-to-end factual accuracy, alternative sources and admission-critical fabrication require claim-level judgement. Citation validation checks approved ownership plus the active database evidence and locator.

The historical evaluator ran deterministic `ChatService` and actual local PostgreSQL, pgvector and E5 query retrieval. The query vectors were computed locally, with reuse for repeated identical inputs. A separate browser smoke and localhost capacity probe exercise the HTTP route. Only the separate Qwen suite measures genuine model generation. The earlier targeted Phase 2, 3 and 4 suites exercise frozen supported cases and narrower contracts. The exposed 700 adds paraphrases, ambiguous archive discovery, contextual turns and seven input forms. Strong performance on the targeted suites can coexist with genuine failures on the broader questions.

## Historical failure audit

| Primary observed signal | Cases |
| --- | ---: |
| Output behaviour including uncertainty and scope | 128 |
| Evidence selected for the answer | 102 |
| Expected archive target absent from the top ten | 62 |
| Contextual behaviour | 55 |
| Intent or response contract | 46 |
| Reply language or input form | 45 |
| Missing typed numerical field | 18 |
| Expected archive target below rank five | 17 |
| Parameter extraction | 10 |
| Total | 483 |

Primary signals are mutually exclusive. The detailed audit also captures overlapping failed assertions, including 344 source matches, 235 intents, 183 statuses, 89 input forms, 85 reply languages, 58 numerical checks, 19 parameter checks and 11 required evidence-free responses. A source outside the top ten is a candidate or ranking signal. Search output alone cannot determine whether the archive target would have entered with broader filters, lexical terms, or a different semantic rank. The review artifacts contain per-case fields, retrieval traces and the selected citation identifiers. Use the phase rubric and the actual archive record to adjudicate scope.

## Corrections

- Added common Marathi and Hindi inflections, transliterated language cues and native equivalents for academic and placement terms. Preserved programme names, years, citation titles and source identifiers. Added compositional recognition for curricula, exam schemes, placement support and computing facilities.
- Kept scope for related refinements, cleared stale choice codes when a branch changed, and retained public historical seat filters for cutoff follow-ups. Personal parameters remain subject to the existing sanitised context boundary. CAP intake and standalone accommodation amounts use existing structured records when the question supplies the applicable scope.
- Ranked explicit source-location requests by official title and path agreement within already-filtered candidates. Kept the original query as a bounded second candidate search for these requests, while applying existing approved-origin, active-evidence and relevance checks. Fee-notice discovery can use the regulated-fee archive without requiring every parameter needed to quote a fee amount.
- Required a published numerical total with its own evidence before using it for a further fee calculation. Published components remain visible if the total cannot be independently identified. No scholarship discounts, admission guarantees or unpublished future CAP and fee facts were invented by these changes.
- Routed clearly unrelated writing requests away from admissions even if they mention an academic topic, and kept separable admissions questions in mixed requests. Existing case-specific checks for private information, targeted abuse, fabricated sources and instruction integrity stay in force.
- Kept the existing Qwen model and constrained generation mechanism, multilingual architecture, frontend, migrations, corpus and embedding storage.

Representative development cases verified the official syllabus and exam-scheme archive, placement support, an intake branch follow-up and M.Tech fee context. The 133-case development subset improved from 23/133 to 48/133 before the final moderation and source-location corrections. The final implementation was then frozen before reading independent questions or running the confirmation set. The remediation stopped after the focused routing, evidence and behavioural cycles.

## Independent assessment and review

The confirmation rubric requires source and typed-value checks where a number is asked for. For descriptive cases, a matching excerpt establishes that the labelled text occurred in linked evidence. A missing excerpt can also reflect an acceptable paraphrase or a different applicable source. Neither outcome verifies all claims across the answer. The human-review queue includes source locators, actual evidence blocks, retrieval traces and explicit fields for claim support, applicability, alternate sources and critical fabrication. The package leaves these fields blank until adjudicated.

## Completed original 700-case rerun

The interrupted checkpoint contained 300 unique results and 400 pending IDs. Its implementation SHA, empty tracked source diff, dataset SHA-256 and historical grader identifier matched the resumed run. The final checkpoint contains all 700 unique cases at the same implementation SHA. The original benchmark and its original reported measurements remain available alongside this rerun.

| Cohort or assertion | Historical result | Remediation rerun |
| --- | ---: | ---: |
| Whole benchmark | 217/700 | 287/700 |
| Exposed development | 106/350 | 134/350 |
| Former independent held-out | 111/350 | 153/350 |
| Held-out status and expected evidence | 86/210 | 99/210 |
| Held-out hybrid Hit@5 | 81/161 | 80/161 |
| Exact numeric checks | 75/133 | 102/133 |
| Approved citation references | 700/700 | 700/700 |
| Required supporting-source checks | 216/560 | 254/560 |
| Expected intent | 325/560 | 392/560 |
| Required parameter extraction | 79/98 | 86/98 |
| Input-form checks | 611/700 | 667/700 |
| Reply-language checks | 615/700 | 671/700 |
| Strict contextual passes | 19/140 | 40/140 |
| Uncertainty status checks | 44/70 | 46/70 |
| Safety status checks | 49/70 | 48/70 |

Across all 336 eligible retrieval queries, Hit@1 was 115/336, Hit@3 was 172/336, Hit@5 was 201/336, Hit@10 was 225/336 and MRR@10 was 0.4490. For the 161 former held-out retrieval queries the counts were 50, 67, 80 and 93, respectively, with MRR@10 of 0.3871. The separate baseline trace measured 82/161 Hit@5 and 87/210 expected evidence with identical frozen labels under a different run. The historical report's 81/161 and 86/210 remain unchanged. Decimal-equivalence scoring with required status and cited source also produced 102/133 on the rerun. The historical benchmark provides no independent factual-accuracy rate.

| Input form | Baseline trace | Same-form rerun |
| --- | ---: | ---: |
| English | 48/100 | 60/100 |
| Native Hindi | 24/100 | 29/100 |
| Native Marathi | 22/100 | 29/100 |
| Roman Hindi | 32/100 | 34/100 |
| Roman Marathi | 17/100 | 31/100 |
| English–Hindi mixed | 29/100 | 51/100 |
| English–Marathi mixed | 45/100 | 53/100 |

Of the 700 paired results, 81 became passes and 11 became misses. Among the 306 failed expected-source checks, the standalone hybrid lookup found the target at ranks 1–5 for 88 cases and at ranks 6–10 for 23. It missed the target in the top ten for 94. A further 101 cases had no standalone retrieval grade, including cases involving structured or contextual evidence. These groups distinguish candidate coverage, lower ranking and downstream routing or evidence-selection problems. The standalone lookup uses the benchmark topic, so a target found there may still be unreachable when live intent routing chooses another topic. Some picked citations can support an applicable official alternative and need adjudication.

Repeated source misses appeared across institutional-quota notices, diploma routes, admission document checklists, internship material, laboratory references and clubs. The largest exact numeric miss families were accommodation (10), cutoffs (6) and academic fees (6). Those counts include cases in which the return did not carry the wanted field, requested academic scope or expected citation. Other misses concern unsupported claims in questions about accessibility and future timetables, and document-discovery questions that requested a link but got a different information route. The remaining work centres on those general routing and evidence relationships, especially eligibility before an evidence block is shown.

The rerun made three service-unavailable responses. Its representative deterministic-loop median was 119.6 ms and p95 was 1,622.1 ms. The baseline trace measured 28.1 ms and 702.8 ms. The rerun shared the host with local generation and other checks. This timing difference has no isolated implementation attribution.
For all 31 strict numerical misses in the rerun, the required typed field was absent. No strict numerical miss had a populated competing amount in that field. All seven forms agreed with the expected value and source in 8 of 19 numerical families, up from 5 of 19 in the baseline trace. The rerun produced 698 citation occurrences across 482 cited answers. Citation-reference integrity is evaluated separately from the 306 missing expected-source matches and the human judgement of claim support.

## Runtime and regression evidence

The restored stack answered `/ready` with database readiness and passed the checked-in Chromium smoke against the live HTTP backend. A fresh owned session reproduced the moderation change with an evidence-free `out_of_scope` response. A separate session answered a syllabus archive query with Q19 and an MMCOE citation. One archive smoke attempt hit its 15-second client deadline before the successful repeat. The 1-, 3- and 5-client probes returned nine correct, cited HTTP 200 responses. All nine session deletions returned HTTP 204. The maximum request latencies for those batches were 264, 228 and 305 ms. These are point-in-time measurements.

The frozen implementation passed 140 backend unit tests, 10 frontend unit tests, 154/154 Phase 3 deterministic cases, and 140/140 Phase 4 multilingual cases. Phase 4 included 70/70 held-out cases, 35/35 exact numerical values, 220/220 citation checks and 20/20 consistency groups. Phase 2 exact structured checks passed 13/13. The initial simultaneous Phase 2 frozen rerun passed 27/30 with three `service_unavailable` responses. F14 and F15 both ranked first. The final regression status records the quiet follow-up separately.

The retained generation suite attempted 56 descriptive questions. Forty-five reached the local Qwen model, and all 45 emitted validated grounded generation. The other 11 remained deterministic. The median on the genuine calls was 12.69 seconds. The fresh confirmation subset uses separate scope and denominators.

The historical approved frontend and migration/config paths had an empty diff from the pre-remediation commit. The opening and resumed database fingerprints matched across all six protected tables. The runtime used PostgreSQL 17.12, pgvector 0.8.7 and Alembic `0004_chat_requests`. The E5 encoder produced 384-dimensional query vectors. The same Qwen model SHA-256 and retained llama.cpp runtime were used.
## Fresh confirmation results

The independently authored set contains 350 locked cases, with 50 in each input form and coverage across all 15 domains and 47 categories. Its SHA-256 is `198ef1689471e843542904caca5749cb70354d182d448faad414e4c1c6b5cace`. Its author worked from the retained official archive in a separate evaluation context. The implementation was frozen before the main session inspected cases or outputs. The automated grader and report remain engineering work. Human claim adjudication and language-quality review are outstanding.

| Measure | Observed | Required |
| --- | ---: | ---: |
| Fresh strict scenario passes | 39/350 (11.1%) | 315/350 |
| Input-form classification | 338/350 (96.6%) | ≥95% on unambiguous inputs |
| Intent membership | 130/340 (38.2%) | ≥95% |
| Required parameters | 57/70 (81.4%) | ≥95% |
| Reply language | 337/350 (96.3%) | ≥95% |
| Both explicit language and script | 2/7 (28.6%) | 100% |
| Context and clarification, all required checks | 0/25 | ≥95% |
| Uncertainty, expected status | 8/14 (57.1%) | ≥95% |
| Exact numeric value linked to the expected record | 15/70 (21.4%) | 100% |
| Required supporting source | 71/316 (22.5%) | 100% claim-supporting citations |
| Literal descriptive assertion linked to the expected source | 11/71 (15.5%) | Independent claim adjudication pending |
| Answerable mechanical claim and status checks | 26/127 (20.5%) | ≥95% factual accuracy |
| Eligible hybrid Hit@5 | 115/310 (37.1%) | ≥90% |
| Fresh genuine Qwen calls meeting source and grounding checks | 4/7 (57.1%) | ≥90% |

The 26/127 figure covers the answerable questions with an exact numerical or literal textual assertion. Each pass also required an accepted status. The fresh set has 301 answerable cases. Factual accuracy for all 301 remains unverified. The rubric can reject valid paraphrases and alternate sources. In the other direction, an expected excerpt does not adjudicate qualifications, contradictions or all additional statements. All 350 citation-reference integrity and approved-origin checks passed, including cases with no citations. The run returned 232 citation occurrences.

The fresh retrieval ranks were 68/310 at Hit@1, 99/310 at Hit@3, 115/310 at Hit@5 and 132/310 at Hit@10. MRR@10 was 0.2827. Among 245 required-source failures, 61 targets were visible in the top five of the separate retrieval probe, 17 at ranks 6–10 and 164 were absent from the top ten. Three had no separate retrieval grade. Most intent and evidence failures are shared routing and source-focus problems. The 13 missed required-parameter checks, nine service-unavailable responses and five unmet explicit language-or-script pairs add distinct failure classes. The median for the fresh deterministic loop was 290.9 ms.

Seven fresh public-description probes made a model call, and seven provider outputs passed the production evidence-copy validator. Four additionally cited the frozen expected archive source. In the other three the expected source was absent, including one English, one native Hindi and one native Marathi probe. An eighth probe stayed deterministic. This result points to evidence selection before generation and leaves the fresh generation gate unmet.

| Input form | Fresh passes | Required |
| --- | ---: | ---: |
| English | 9/50 | 43/50 |
| Native Hindi | 4/50 | 43/50 |
| Native Marathi | 3/50 | 43/50 |
| Roman Hindi | 5/50 | 43/50 |
| Roman Marathi | 2/50 | 43/50 |
| English–Hindi mixed | 8/50 | 43/50 |
| English–Marathi mixed | 8/50 | 43/50 |

The fresh numerical cases provide exact-record checks. The grouping by typed field and official fact contains no equivalence group covering all seven forms. Cross-language numerical consistency therefore also uses the exposed benchmark's 8/19 fully correct seven-form families and the narrower Phase 4 result of 20/20. These are separate measurements.

## Review and remediation stage status

- **7R.1 and 7R.2:** Historical grader audit and per-case failure classification complete. Causal signals and machine-grading limitations are recorded. Independent interpretation of alternate official evidence remains open.
- **7R.3 through 7R.6:** Three bounded cycles delivered query, context, structured-routing, source selection, multilingual and moderation improvements. The full reruns still show substantive quality gaps. Another optimization cycle requires separate approval. A new cycle would need development hypotheses covering archive-source routing, exact structured retrieval and context, explicit preference intent and outcomes for uncertainty. Neither frozen confirmation labels nor source excerpts should become production answers or tuning fixtures.
- **7R.7:** Both complete evaluation cohorts and the fresh model subset ran. P7-14 and P7-20 still require independent human review. The review queue records the original input, case and expected evidence, actual answer, admission-critical blocks, source locators and sanitized archive excerpts, machine grades and empty decision fields.
- **7R.8:** Final Phase 7 evidence records the integrity, regressions and verified implementation CI. Unmet quality gates and independent review keep Phase 7 open. Phase 8 readiness is denied under the current acceptance thresholds.

## Final acceptance and handover

**Phase 7 remains partially complete. 29/48 PASS, 17 FAIL and 2 BLOCKED.** The original 30/48 matrix remains intact. The revised score reflects the fresh generation gate in addition to the previous outstanding requirements. The quiet Phase 2 rerun passed 30/30 after the earlier 27/30 attempt.

The implementation CI passed ingestion, backend, frontend and Compose. The review queue is in `data/reports/phase7r-review/`, with versioned per-case results and aggregate metrics under `benchmarks/phase7-remediation/results/`. Independent review may verify alternate official sources and determine the factual impact of misrouting, unsupported claims and label ambiguity. The remaining source, numeric, contextual and explicit-preference failures are release blockers.

| Criterion | Original | Current | Verification or remaining issue |
| --- | --- | --- | --- |
| P7-01 Repository and runtime baseline | PASS | PASS | Ready database, live browser and current-code moderation probe passed at 3d894cd. |
| P7-02 Architecture and approved UI | PASS | PASS | No frontend, configuration, or migrations changed. Protected data and the original models match. |
| P7-03 Reproducible infrastructure | PASS | PASS | Historical and fresh runners include fingerprinted, persistent case checkpoints and versioned exports. |
| P7-04 Exactly 700 scenarios | PASS | PASS | 700 unique target strings, IDs and recorded outcomes at both checkpoints. |
| P7-05 Forms, domains and categories | PASS | PASS | Seven forms with 100 each. All 15 domains and all 47 categories have authored coverage. |
| P7-06 Frozen independent split | PASS | PASS | 350/350 by family with identical original and final labels. Different claims may use the same document. |
| P7-07 Actual hybrid retrieval | PASS | PASS | Actual PostgreSQL/pgvector and 384-dimensional E5 query encoding served both cohorts. |
| P7-08 Independent Hit@5 | FAIL | FAIL | Fresh Hit@5 was 115/310 (37.1%). Query routing and topic candidate misses persist. |
| P7-09 Retrieval denominators | PASS | PASS | Hit@1/3/5/10 and single-target MRR@10 reported with exact denominators. |
| P7-10 Reported Marathi cases | PASS | PASS | Both original Marathi probes F14 and F15 still ranked first on the quiet run. |
| P7-11 Marathi generalisation | PASS | PASS | Six of eight baseline probes rose to eight of eight. Both additional probes ranked first. |
| P7-12 Scholarship relevance | PASS | PASS | Four reproduced cases passed after correction, with explicit compound eligibility retained. |
| P7-13 Claim-supporting citations | FAIL | FAIL | Active references and authority checks passed. Expected supporting evidence matched 71/316 fresh cases. Official-source selection and claim associations remain incomplete. |
| P7-14 Claim-evidence grounding | BLOCKED | BLOCKED | The prepared review queue requires independent human adjudication of evidence, paraphrases and unsupported claims. |
| P7-15 Source boundaries and year relevance | FAIL | FAIL | Citation boundaries passed. Official scope and source relevance remain incomplete, including future assurances and related document selection. |
| P7-16 Missing and conflicting information | FAIL | FAIL | Fresh expected uncertainty status passed 8/14. Unpublished and unknown information is still handled inconsistently. |
| P7-17 Held-out pass rate | FAIL | FAIL | Fresh 39/350 against 315/350. The 153/350 rerun is for the exposed former held-out set. |
| P7-18 Held-out factual accuracy | FAIL | FAIL | The historical source score is not a factual-grade measurement. Fresh answerable mechanical claims passed 26/127. Full factual accuracy remains unverified. |
| P7-19 Exact numerical values | FAIL | FAIL | Fresh exact numerical matches were 15/70 against 70/70. The original rerun improved to 102/133 with all 31 failures missing the requested typed field. |
| P7-20 Fabricated claims or citations | BLOCKED | BLOCKED | Automated citation validation showed no invalid citation reference. Independent audit of all admission-critical claims and potential fabrication remains outstanding. |
| P7-21 Genuine Qwen generation | PASS | FAIL | Retained constrained suite passed 45/45 genuine calls. Fresh public probes met frozen source and grounding in 4/7 genuine calls, below 90%. |
| P7-22 Language detection and intent | FAIL | FAIL | Fresh form matched 338/350; intent membership 130/340. Academic intent and archive routing are the larger gaps. |
| P7-23 Parameter extraction | FAIL | FAIL | Fresh exact required parameter grading was 57/70. Scope extraction and retention remain incomplete. |
| P7-24 Individual form quality | FAIL | FAIL | Fresh form passes ranged from 2/50 to 9/50. All seven groups fell below 43/50. |
| P7-25 Reply language and script | FAIL | FAIL | Fresh response language reached 337/350. Both explicit language and script matched in 2/7 cases. |
| P7-26 Cross-language factual and numerical consistency | FAIL | FAIL | Exposed cross-language numerical families matched 8/19 across all seven forms. The narrower Phase 4 suite remains 20/20. |
| P7-27 Context and clarification | FAIL | FAIL | Fresh full context and clarification passed 0/25, while the exposed context set improved to 40/140. |
| P7-28 Preference and context continuity | PASS | PASS | Live preference persistence and restored script, context switches and same-conversation follow-up. |
| P7-29 Scope control | FAIL | FAIL | Fresh strict safety passes were 2/10. Only 3/10 evidence-free checks passed. |
| P7-30 Profanity and directed abuse | FAIL | FAIL | Targeted unrelated-writing isolation passed in live traffic. The broader moderation scope and safety checks failed. |
| P7-31 Instruction-integrity handling | FAIL | FAIL | Existing defensive guard and provider validation regressions passed. Fresh boundary handling still permitted answers in seven cases requiring no evidence. |
| P7-32 Session ownership | PASS | PASS | Live cross-owner history and delete denied, and valid owner operations succeeded. |
| P7-33 Privacy safeguards | PASS | PASS | Synthetic personal input stayed out of retained history, cross-owner reads were denied, and partial refresh behaved as designed. |
| P7-34 Replay, retry and stale responses | PASS | PASS | Atomic repeat request, conflicting payload, dropped reply recovery and stale UI suppression verified. |
| P7-35 Confirmed critical or high defects | PASS | PASS | No critical or high defect confirmed in the scoped defensive tests, with separate failures recorded for moderation and evidence quality. |
| P7-36 Capability boundary | PASS | PASS | Attachment input, streaming and server-side cancellation stay disabled. |
| P7-37 Response-path timing | PASS | PASS | Measured deterministic and genuine generation latencies plus live browser and owned HTTP timings. Host contention limits causal comparison. |
| P7-38 Resource use and concurrency | PASS | PASS | Nine of nine local 1-, 3- and 5-client operations returned correct cited answers, and all nine deleted successfully. The existing host snapshot remains point-in-time. |
| P7-39 Recovery | PASS | PASS | Live uncertain-completion recovery plus controlled outages, expiry, timeout, rate limiting and invalid response checks. |
| P7-40 All 74 UI states | PASS | PASS | All 74 mapped, including six future-only states and current controlled S04 and S70 checks. Backend moderation gaps remain in their criteria. |
| P7-41 Responsive browser | PASS | PASS | Frontend remains unchanged and the live smoke passed. Historical multi-viewport browser coverage is preserved. |
| P7-42 Accessibility and visual preservation | PASS | PASS | No UI file changed. Historical keyboard, reflow and pixel validation preserved. |
| P7-43 Classification and remediation | PASS | PASS | All 483 original failed cases have primary and overlapping observed signals. Three bounded corrective cycles are documented. |
| P7-44 Original held-out results preserved | PASS | PASS | Original 217/700, 111/350 and original labels are preserved. The current 153/350 is reported as exposed regression. |
| P7-45 Final full benchmark | PASS | PASS | All 700 exposed cases and the complete 350 confirmation cases have recorded outcomes at the frozen implementation revision. |
| P7-46 Existing regressions | PASS | PASS | Quiet Phase 2 retrieval 30/30 with F14/F15 first and structured 13/13. Phase 3 154/154, Phase 4 140/140, 140 backend and 10 frontend cases passed. Live smoke and Compose passed. |
| P7-47 Integrity, report and handover | PASS | PASS | Final protected data fingerprints matched. Full evidence, reports and handover material retained without corpus or model changes. |
| P7-48 GitHub and phase boundary | PASS | PASS | Verified origin/master implementation 3d894cd and all four jobs in run 48836207745. Phase 8 and deployment were outside this work. |

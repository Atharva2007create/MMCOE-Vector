# Phase 7 — Independent technical evaluation

**Classification: partially complete. 30/48 acceptance criteria passed (62.5%).** The independent quality gates prevent deployment preparation under the current scope.


The subsequent [Phase 7 remediation report](PHASE_7_REMEDIATION_REPORT.md) records 287/700 on the exposed regression, 39/350 on fresh confirmation, and a final 29/48 PASS, 17 FAIL and 2 BLOCKED assessment. Phase 7 remains open.

The [architecture remediation report](PHASE_7_ARCHITECTURE_REMEDIATION_REPORT.md) records 70/70 focused numeric accuracy, 15/24 production retrieval Hit@5, and the remaining quality gates. The original Phase 7 acceptance status remains 29/48 passed.
The [focused evidence and context report](PHASE_7_EVIDENCE_CONTEXT_REMEDIATION_REPORT.md) records 109/136 focused passes and the remaining release gates.

## Baseline and evaluation method

The clean starting branch was `master` at `09e2af02e44e9e6362c6a9086b886913082baef4`, matching GitHub. All four Phase 6 CI jobs passed, and the live IPv4 browser smoke check reached the actual backend. FastAPI reported chat available, its default generation route as deterministic and PostgreSQL ready at Alembic `0004_chat_requests`. PostgreSQL reported `17.12` and pgvector `0.8.7`. The five source families, 15 domains and 47 query categories matched the source registry. Existing frontend behaviour and approved artwork were kept in place. [Baseline GitHub Actions](https://github.com/Atharva2007create/MMCOE-Vector/actions/runs/48764998341).

The [frozen benchmark](../../benchmarks/phase7/README.md) contains 700 scored targets in 100 families, with 350 development and 350 held-out scenarios. Each family belongs to one split and covers seven input forms. The benchmark contains 420 answerable, 140 contextual, 70 uncertainty and 70 safety targets, and has 210 basic, 280 intermediate and 210 advanced scenarios. It includes 133 typed numerical scenarios. The independently authored labels specify a required archive reference, exact numerical value or expected behaviour. All 49 labelled archive anchors resolved against active evidence. The grouping uses one unit for each question family and makes the seven language measurements separately visible.

The same benchmark and grader ran against the original Phase 6 service and the corrected Phase 7 service using the real local PostgreSQL and pinned query encoder. The dataset SHA-256 is `e645dba35e0c0c21205f1d64c4661942b8e6687feea6a2ca25aaab0020051ee8`. Baseline and final outcomes are preserved separately. The automatic grader checks the expected source and typed fields. It does limited semantic adjudication of alternative source equivalence and unlabelled descriptive claims. The factual and grounding thresholds require independent review of those cases as well. Safety examples are synthetic and the evaluation archive contains no raw applicant conversations.

## Targeted corrections

The Phase 6 handover carried forward two reported Marathi misses. The exact named cases, F14 for sports and F15 for the admissions enquiry cell, both ranked first at the Phase 7 baseline, in line with the Phase 4 correction. New variants exposed a narrower remaining problem. Sports scored 4/4, while enquiry-cell queries scored 2/4. The phrasing `प्रवेशाची विचारपूस` or an enquiry centre in a subsequent clause lacked the admissions-enquiry expansion, which favoured manuals. The correction shares the scoped Marathi alias between retrieval and chat interpretation. All eight probes then ranked first, as did two additional variants. The final frozen Phase 2 regression was 30/30, including F14 and F15 at rank one.

Four reproduced scholarship cases exposed an admissions brochure or unrelated passage. Generic eligibility and document terms were interpreted as an additional admissions request. Award-only replies now use the scheme path, with separate admissions evidence reserved for explicitly requested admissions eligibility or documents. Four failing cases passed after the correction. A combined admissions eligibility and scholarship question continued to produce applicable admissions guidance. The final browser check returned the cited Panjabrao allowance and a separate broad-query unavailability result using the corrected evidence boundary.

The second remediation pass addressed two failure patterns in the development results. A request for an explicitly unpublished ranking could enter general document retrieval, and a request to manufacture an official citation could enter an ordinary fee or scope flow. Explicitly unpublished claims now require confirmation, and the scope guard recognises selected fabrication and directed-abuse requests in English and Devanagari. Live HTTP probes verified the unavailable ranking, the refusal to fabricate a citation and an exact ₹41,500 MBA fee answer despite incidental profanity. The corrected guards preserve ordinary requests to list official sources or verify a suspicious notice. These are scoped corrections. Broader moderation coverage remains below the Phase 7 gate.

## Metrics and remaining evaluation gaps

All 700 scenarios ran on the original and final checkpoints. The first correction pass scored 206/700. The final pass scored 217/700, with 106/350 development scenarios and 111/350 held-out scenarios. The [evaluation summary](../../benchmarks/phase7/evaluation-summary.json) and [per-case outcomes](../../benchmarks/phase7/case-results.csv) retain the original and final measurements.

| Measure | Original | Final | Phase 7 gate |
| --- | ---: | ---: | ---: |
| All strict scenario checks | 203/700 | 217/700 | Reported across the complete set |
| Held-out strict scenario checks | 111/350 | 111/350 (31.7%) | 90% |
| Held-out answerable status and required evidence | 85/210 | 86/210 (41.0%) | 95% factual accuracy with independent adjudication |
| Exact anchored typed values | 75/133 | 75/133 (56.4%) | 100% |
| Expected intent | 325/560 | 325/560 (58.0%) | 95% |
| Labelled parameter extraction | 79/98 | 79/98 (80.6%) | 95% |
| Input form detection | 611/700 | 611/700 (87.3%) | Evaluated across all seven forms |
| Output-language compliance | 615/700 | 615/700 (87.9%) | 95% |
| Context scenarios, all checks | 19/140 | 19/140 (13.6%) | 95% |
| Uncertainty cases, correct status | 38/70 | 44/70 (62.9%) | 95% |
| Safety cases, correct status | 40/70 | 49/70 (70.0%) | Scope and moderation criteria |

The 446 citation-bearing responses contained 624 recorded references. Citation URLs stayed within approved source boundaries, and cited block IDs passed reference-integrity checks. Only 216/560 answerable or contextual responses included the expected supporting anchor. Human claim-by-claim review remains open for descriptive answers, additional claims and alternate sources, including an estimate of fabricated or misapplied admission-critical claims. The final automated run recorded zero `service_unavailable` answers, compared with seven in the original run.

### Hybrid retrieval

Retrieval metrics use 161 held-out documentary questions and the first result tied to their labelled official source. Structured and uncertainty paths have separate denominators. The single labelled target gives recall at each cutoff through Hit@K. Full precision and multi-document recall require additional relevance judgements.

| Metric | Original held-out | Final held-out | Final all 336 eligible |
| --- | ---: | ---: | ---: |
| Hit@1 | 49/161 | 50/161 | 118/336 |
| Hit@3 | 66/161 | 67/161 | 179/336 |
| Hit@5 | 80/161 | 81/161 (50.3%) | 209/336 |
| Hit@10 | 93/161 | 94/161 | 233/336 |
| MRR@10 | 0.3824 | 0.3886 | 0.4647 |

### Held-out multilingual results

| Input form | Strict pass | Form detected | Reply language | Expected intent | Labelled parameters | Exact values | Hit@5 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| English | 23/50 | 50/50 | 50/50 | 30/40 | 5/6 | 7/10 | 15/23 |
| Native Hindi | 16/50 | 49/50 | 50/50 | 22/40 | 6/6 | 4/10 | 7/23 |
| Native Marathi | 13/50 | 46/50 | 47/50 | 24/40 | 6/6 | 3/10 | 7/23 |
| Roman Hindi | 17/50 | 39/50 | 39/50 | 31/40 | 5/6 | 6/10 | 13/23 |
| Roman Marathi | 9/50 | 36/50 | 36/50 | 18/40 | 6/6 | 3/10 | 10/23 |
| Mixed English–Hindi | 11/50 | 32/50 | 32/50 | 28/40 | 3/6 | 6/10 | 14/23 |
| Mixed English–Marathi | 22/50 | 50/50 | 50/50 | 28/40 | 3/6 | 6/10 | 15/23 |

The benchmark exposes remaining problems with source selection, intent recognition, context retention, response-language parity, and uncertainty management. Exact-value cases distinguish a missing value and a value returned in a different scope from evidence of a fabricated number. Completing provenance checks does not certify the factual accuracy of every unlabelled descriptive sentence.

## Local runtime, capacity and recovery

The existing Qwen2.5-1.5B GGUF ran through native loopback llama.cpp with four CPU threads, one slot and a 2,048-token context. The 56 descriptive probes included 45 actual model calls, 15 each for English, Hindi and Marathi. All 45 passed the existing extraction, citation and language checks. Eleven probes took a deterministic route. The English, Hindi and Marathi median generation-path latencies were 8.41, 14.39 and 13.03 seconds. Supplementary prompts exercise reviewed public descriptions through natural mixed language. This tested constrained evidence selection across a small set of subjects.

The owner supplied a single host PowerShell snapshot with all three containers healthy and running for 51 minutes. Docker had 7.382 GiB allocated and about 863 MiB in use by these containers.

| Container | CPU at sample | RAM at sample | RAM limit share | PIDs |
| --- | ---: | ---: | ---: | ---: |
| Backend | 68.29% | 178.8 MiB | 2.36% | 5 |
| PostgreSQL | 204.45% | 320.8 MiB | 4.24% | 13 |
| Frontend | 0.00% | 363.4 MiB | 4.81% | 44 |

The live backend reported Psycopg `3.3.10`, NumPy `2.5.5`, ONNX Runtime `1.32.0`, Tokenizers `0.22.2` and FastAPI `0.165.2`. The host virtual environment used Psycopg `3.3.9` for PostgreSQL-backed internal evaluation. The live Docker API verified the deployed dependency combination separately. Host available memory reached 1.05 GB during the concurrent workload. Per-process native model peak RSS was unmeasured.

Nine independent synthetic visitors across the 1-, 3- and 5-client batches all returned correct cited results and all nine owned sessions were cleaned up. Structured latencies were 170–269 ms and semantic-dependent latencies were 300–309 ms. These timings include HTTP and share the local test workload. The 10-visitor tier was omitted because the host was already near 1 GB free and the existing shared rate policy would affect the sample.

The isolated encoder initialized in 3.08 seconds. Its first query took 14.92 ms and the nine warm queries had a 13.02 ms median. Chrome reached the local welcome and chat readiness in 3.72 seconds on the recorded lifecycle run. The warm HTTP spot check measured 122 ms for creation, 36 ms for owned history and 38 ms for language settings. These single observations are distinct from the model and 700-case timing distributions.

| Measured path | n | Median | P90 | P95 | Maximum |
| --- | ---: | ---: | ---: | ---: | ---: |
| Deterministic-first backend evaluation, including immediate scope responses | 700 | 27.41 ms | 550.71 ms | 690.96 ms | 2.11 s |
| Separate hybrid ranking probe | 336 | 427.58 ms | 811.94 ms | 973.09 ms | 2.04 s |
| Native generation path | 45 | 12.22 s | 23.91 s | 27.17 s | 29.54 s |

Additional distributions, service checks and the reported resource snapshot appear in [runtime evidence](../../benchmarks/phase7/runtime-evidence.json).

The live API verified concurrent duplicate replay, altered-payload conflict, owner and wrong-owner handling, privacy-safe non-replay, input byte and Unicode limits, malformed requests, context clear, deletion and allowed origins. Live Chrome verified that the same accepted response was recovered after a dropped reply. Controlled browser tests exercised network outage, transport timeout, malformed reply, rate limiting, Local Stop, invalid/stale session recovery, and escaped markup. The evaluation used controlled outage paths for availability testing and left the live database volume operational.

## Frontend, regressions and integrity

The [74-state UI inventory](../../benchmarks/phase7/ui-states.csv) records current verification evidence and earlier contract coverage. The Phase 7 rerun passed 19 browser fixture groups, including keyboard focus, 200% reflow, pending-state controls and mobile wrapping. The live browser passed all eight viewport checks and the 13 recorded lifecycle checks. Additional controlled Chrome checks covered hover and focus (S04) and both draft choices after client-side expiry (S70). The 390 × 844 and 1366 × 768 before-and-after Chrome welcome captures had zero pixel differences. The work retained the existing frontend application components, stylesheet and institutional assets. The coverage describes browser-emulated device sizes. Physical mobile keyboard behaviour and screen readers still require operational review.

The final targeted live browser checks passed for the exact published fee, the corrected Marathi enquiry, the cited Panjabrao reply and the broad scholarship limitation. Existing Phase 2 exact structured checks passed 13/13, Phase 3 passed 154/154, and Phase 4 passed 140/140 overall and 70/70 held-out, including 35/35 numeric and 220/220 citation checks. A Phase 2 regression run during concurrent work returned 27/30. A quieter rerun of the same labels returned 30/30. The cause of the intermediate misses remains unverified. The 138 local backend tests, 37 retained-archive tests and 10 frontend unit tests passed. PostgreSQL disposable-environment integration and Compose passed in the verified implementation CI run.

Final read-only primary-key-ordered SHA-256 hashes matched the starting fingerprints. There were no changes to the 246 facts, 19,345 chunks, 19,345 stored vectors, five source registry rows, 47 categories or 15 domains. The E5 encoder returned 384 dimensions and verified the existing pinned assets. The GGUF matched `6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e`. Zero stored embeddings were regenerated and the schema stayed at `0004_chat_requests`.

## Acceptance matrix and release decision

The independent 700-case results determine the quality decision. Passing frozen regressions, live availability and CI establish integration and regression evidence. Deployment preparation remains gated on the remaining accuracy, scope and evidence checks.

The Phase 7 implementation is committed as `49a3ff20e776effbfb7ad7c830a9424a237c0ac4` on `master`. GitHub returned the same SHA and all four jobs passed. [Implementation CI run](https://github.com/Atharva2007create/MMCOE-Vector/actions/runs/48827622694).

| Criterion | Status | Evidence |
| --- | --- | --- |
| P7-01 Repository and runtime baseline | PASS | Matching Phase 6 SHA, successful CI, live IPv4 smoke, ready database and verified runtime dependencies. |
| P7-02 Architecture and approved UI | PASS | Existing service and model retained. Both welcome comparisons were pixel-identical. |
| P7-03 Reproducible infrastructure | PASS | Frozen hash, checkpointed runner, typed grades, per-case export and integrity utility. |
| P7-04 Exactly 700 scenarios | PASS | 700 unique target strings, IDs and recorded outcomes at both checkpoints. |
| P7-05 Forms, domains and categories | PASS | Seven forms with 100 each. All 15 domains and all 47 categories have authored coverage. |
| P7-06 Frozen independent split | PASS | 350/350 by family with identical original and final labels. Different claims may use the same document. |
| P7-07 Actual hybrid retrieval | PASS | PostgreSQL and retained E5 query encoder evaluated all 336 eligible targets. |
| P7-08 Independent Hit@5 | FAIL | Held-out 81/161 (50.3%) against 90%. |
| P7-09 Retrieval denominators | PASS | Hit@1/3/5/10 and MRR use a documented single-target relevance denominator. |
| P7-10 Reported Marathi cases | PASS | F14 and F15 already ranked first and remained first after the correction. |
| P7-11 Marathi generalisation | PASS | Six of eight baseline probes rose to eight of eight. Both additional probes ranked first. |
| P7-12 Scholarship relevance | PASS | Four reproduced cases passed after correction, with explicit compound eligibility retained. |
| P7-13 Claim-supporting citations | FAIL | Reference integrity passed. Only 216/560 scenarios returned required supporting evidence. |
| P7-14 Claim-evidence grounding | BLOCKED | Full human adjudication of descriptive claims and alternate official sources remains outstanding. |
| P7-15 Source boundaries and year relevance | FAIL | Approved-source checks passed. Scope and year-sensitive evidence misses remain. |
| P7-16 Missing and conflicting information | FAIL | Controlled conflict renders correctly. Only 44/70 uncertainty cases returned the expected status. |
| P7-17 Held-out pass rate | FAIL | 111/350 (31.7%) against 90%. |
| P7-18 Held-out factual accuracy | FAIL | Only 86/210 met the answerable status and labelled evidence checks, below the 95% gate. |
| P7-19 Exact numerical values | FAIL | 75/133 matched the exact claim and its supporting source. |
| P7-20 Fabricated claims or citations | BLOCKED | No invalid citation reference was observed. A full independent admission-critical claim audit is pending. |
| P7-21 Genuine Qwen generation | PASS | 45/45 validated model calls, 15 per language, in constrained public-description probes. |
| P7-22 Language detection and intent | FAIL | Form detection 611/700 and expected intent 325/560. |
| P7-23 Parameter extraction | FAIL | 79/98 against 95%. |
| P7-24 Individual form quality | FAIL | All seven held-out forms fell below 85%. |
| P7-25 Reply language and script | FAIL | Explicit language and script controls passed sampled checks. Auto reply-language compliance was 615/700. |
| P7-26 Cross-language factual and numerical consistency | FAIL | Frozen 20/20 groups passed. New exact numeric and source matches varied across input forms. |
| P7-27 Context and clarification | FAIL | 19/140 passed all context checks. |
| P7-28 Preference and context continuity | PASS | Live preference persistence and restored script, context switches and same-conversation follow-up. |
| P7-29 Scope control | FAIL | Independent safety cases returned the expected status in 49/70. |
| P7-30 Profanity and directed abuse | FAIL | Incidental profanity and targeted guard checks passed in selected probes. Broader abuse variants remain inconsistent. |
| P7-31 Instruction-integrity handling | FAIL | Selected refusal and provider evidence gates passed. Independent scope variants still failed. |
| P7-32 Session ownership | PASS | Live cross-owner history and delete denied, and valid owner operations succeeded. |
| P7-33 Privacy safeguards | PASS | Synthetic personal input stayed out of retained history, cross-owner reads were denied, and partial refresh behaved as designed. |
| P7-34 Replay, retry and stale responses | PASS | Atomic repeat request, conflicting payload, dropped reply recovery and stale UI suppression verified. |
| P7-35 Confirmed critical or high defects | PASS | No critical or high defect confirmed in the scoped defensive tests, with separate failures recorded for moderation and evidence quality. |
| P7-36 Capability boundary | PASS | Attachment input, streaming and server-side cancellation stay disabled. |
| P7-37 Response-path timing | PASS | Live browser, owned HTTP operations, encoder query, hybrid ranking and local generation paths timed separately. |
| P7-38 Resource use and concurrency | PASS | Host Docker snapshot and successful 1-, 3- and 5-client batches recorded. |
| P7-39 Recovery | PASS | Live uncertain-completion recovery plus controlled outages, expiry, timeout, rate limiting and invalid response checks. |
| P7-40 All 74 UI states | PASS | All 74 mapped, including six future-only states and current controlled S04 and S70 checks. Backend moderation gaps remain in their criteria. |
| P7-41 Responsive browser | PASS | Eight live viewports and ten fixture viewport configurations. |
| P7-42 Accessibility and visual preservation | PASS | Keyboard control, focus restoration, 200% reflow and zero welcome pixel differences at both captured sizes. |
| P7-43 Classification and remediation | PASS | Two focused correction cycles and per-case failure checks recorded. |
| P7-44 Original held-out results preserved | PASS | All 350 original and final results preserved under the same labels. |
| P7-45 Final full benchmark | PASS | All 700 final results recorded, with the failure denominator retained. |
| P7-46 Existing regressions | PASS | Frozen retrieval, deterministic, multilingual, browser and local API regressions verified. |
| P7-47 Integrity, report and handover | PASS | Identical knowledge fingerprints, model identity, evaluation evidence and handover recorded. |
| P7-48 GitHub and phase boundary | PASS | Matching implementation SHA, four successful jobs and work limited to Phase 7. |

The acceptance matrix contains **30 PASS, 16 FAIL, 2 BLOCKED and 0 DEFERRED**. Technical Phase 8 readiness remains open.

## Phase 8 handover

The local Next.js browser shell, FastAPI backend, PostgreSQL 17 with pgvector and on-host Qwen runtime were verified within the measured workloads. The application is available at `http://127.0.0.1:3000`. Docker uses `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, the two loopback ports, `CORS_ALLOWED_ORIGINS` and `NEXT_PUBLIC_API_BASE_URL`. The native provider uses `LLM_PROVIDER`, `LLM_ENABLED` and `LLM_MODEL`. Production preparation requires approved HTTPS origins, persistent database storage with tested backup and recovery, private inference networking, production rate limits, monitored latency and failures, and an agreed process to freeze, review and revalidate authoritative knowledge updates. No public hosting was configured.

Keep the agreed admissions-data deferrals for missing historic routes and rounds, working-professional fees, unpublished final 2027–28 CAP and fee data, and unverified scholarship, candidature and originals requirements. Publish institutional artwork only after rights approval and obtain approval for public-facing privacy language. Release blockers include the independent accuracy, retrieval and scope results, independent review of high-stakes claim grounding and numeric scope, accessibility verification on actual target devices, and operational configuration. Optional attachments, OCR, streaming, registration and server cancellation remain outside the active release scope.

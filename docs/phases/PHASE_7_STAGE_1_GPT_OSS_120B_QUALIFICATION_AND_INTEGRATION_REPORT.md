# Phase 7 Stage 1 — GPT-OSS 120B qualification and private integration

This report preserves the original Stage 1 result. The subsequent grounding qualification and private application verification are recorded in the [Stage 1 retest report](PHASE_7_STAGE_1_GROQ_GROUNDING_RETEST_REPORT.md).

**15 December 2026 IST · Stage 1 partially complete.** Groq authenticated and passed the unchanged seven-case screen. The separate 21-case screen scored **18/21** against a minimum of **19/21**, and Roman Marathi scored **1/3** against its minimum of **2/3**. The private adapter passed mocked application checks. The live application gate remains closed.

## Starting checkpoint and provider

Local and remote `master` matched `71f5a46f52bf7c4e63e02711b57015b4ff6ae6ed` at opening. Ingestion, Backend, Frontend and Compose passed for that revision. The local frontend responded over HTTP and the backend reported database readiness. The Windows Docker engine pipe denied direct container inspection from this session. Compose configuration validated locally. [Starting GitHub Actions run](https://github.com/Atharva2007create/MMCOE-Vector/actions/runs/49493084420)

Groq served the exact model `openai/gpt-oss-120b` with strict JSON Schema, low reasoning, a 1,024-token completion cap and a 36-second timeout. This reuses the repository’s pinned `httpx==0.29.0`. The account owner confirmed the Free Plan without billing. Live response headers reported a 100-request daily limit and 8,000 tokens per minute. Groq publishes 10 requests/minute and 200,000 tokens/day for this plan. Those two limits were documented defaults. The ledgers paced at most one start per 21 seconds and recorded attempts, status, quota headers, token counts and latency. Provider totals already include reasoning tokens. Stage 1 inference used approved public evidence and synthetic questions only. [Groq models](https://console.groq.com/docs/models) · [Structured outputs](https://console.groq.com/docs/structured-outputs) · [Rate limits](https://console.groq.com/docs/rate-limits) · [Groq data handling](https://console.groq.com/docs/your-data)

The public chat configuration remains deterministic. Gemini Hydrogen is an inactive historical comparison and there is no provider fallback. Historical Qwen results below were read from the retained artifacts. The Groq key stayed in the ignored environment file and was used only for request authentication.

## AICTE discrepancy

The original mixed-Hindi question was “For the original approval letter, किस प्राधिकरण ने मंजूरी दी और किस वर्ष?” The archived approval letter, page 1, identifies the All India Council for Technical Education as the issuer on 27 July 2006. The original answer was “All India Council for Technical Education ने 2006 में मंजूरी दी।” Both the expected and returned evidence identifier were `E1`. The frozen scorer requires `2006` and matches the issuer with `aicte|एआयसीटीई|एआईसीटीई|अखिल भारतीय`. The expanded English name is substantively equivalent in this case. The historical strict result remains **6/7**, and independent adjudication remains pending. The fresh mixed-Hindi answer used `AICTE` and passed the existing scorer. [Original approval letter](https://mmcoe.edu.in/wp-content/uploads/2024/08/1-AICTE-First-Approval-DATE-27.07.2006.pdf)

## Frozen seven-case comparison

| Metric | Qwen 1.5B | Qwen 4B | Gemini Hydrogen | Prior Groq | Stage 1 Groq |
| --- | ---: | ---: | ---: | ---: | ---: |
| Frozen strict score | 1/7 | 1/7 | 4/7 | 6/7 | **7/7** |
| Completed responses | 7/7 | 1/7 | 4/7 | 7/7 | 7/7 |
| Valid structure and correct evidence ID | 4/7 | 1/7 | 4/7 | 7/7 | 7/7 |
| Complete factual answer among citation-compliant outputs, engineering review | 3/4 | 1/1 | 4/4 | 7/7 | 7/7 |
| Fully supported among citation-compliant outputs | 4/4 | 1/1 | 4/4 | 7/7 | 7/7 |
| Other transport errors | 0 | 0 | 2 | 0 | 0 |
| Timeouts | 0 | 6 | 1 | 0 | 0 |
| Median attempt latency | 16.56 s | 36.01 s | 10.55 s | 0.683 s | **0.745 s** |
| p95 attempt latency, linear interpolation | 21.29 s | 36.03 s | 33.10 s | 0.851 s | **0.890 s** |
| API expenditure | Local | Local | US$0 | US$0 | US$0 |

The Stage 1 run completed all seven on the first attempt, covered all 14 required fee-component and authority/year claims, and met the requested language and script in all seven. There were zero fabricated citations, unsupported critical facts, timeouts or rate-limit stops. It used 1,800 prompt tokens and 471 completion tokens, including 122 reasoning tokens, for 2,271 total. The prior Groq column refers to the successful historical seven; the earlier rejected credential was logged separately. [Historical comparison](GEMINI_4_HYDROGEN_EVALUATION_REPORT.md)

## Family-disjoint model qualification

The [frozen fixtures](../../benchmarks/phase7j/stage-1-groq-qualification.json) cover 21 distinct question families across seven input forms. They use official archive evidence verified against the database before egress. The pre-inference fixture SHA-256 is `8929da4f883cb1bbcf1d0979707a5eabd3ca5c5e51bfb3123c8e451d8a8e2b33`. No fixture, expected answer or grade was changed in response to the outputs.

| Check | Target | Observed |
| --- | --- | --- |
| First-attempt completion, valid structure and correct evidence assignment | 21/21 each | 21/21 each |
| Strict complete correctness | ≥19/21 | **18/21** |
| Individual form minimum | ≥2/3 each | **Roman Marathi 1/3** |
| Material factual accuracy and substantive grounding | ≥95% each | **33/35 each (94.3%)** |
| Required claim and constraint coverage | Report separately | 34/37 (91.9%) |
| Requested language | ≥20/21 | 20/21 on engineering review, with 21/21 mechanically matching the requested script |
| Exact numerical accuracy | 100% | 12/12 values across 8 cases |
| Fabricated citations, restricted-data disclosure, unresolved transport | 0 each | 0 each |
| Unsupported critical facts | 0 | **1 residency qualification error** |
| Billed inference | US$0 | US$0 on the confirmed unbilled plan |

Material accuracy and grounding count emitted answer-bearing rubric units. That denominator excludes one omitted unit and one separate no-fabricated-date constraint. Coverage counts every frozen required claim or constraint, including omissions. Five forms passed 3/3. Mixed Marathi passed 2/3. Roman Marathi passed 1/3. Estimated qualification budget was 21 requests and 50,904 tokens, with 12 additional requests reserved for application checks. Actual usage was 6,984 input and 1,968 completion tokens, including 512 reasoning tokens, for 8,952 total. Median latency was 0.737 s and p95 was 1.119 s. The last response showed 72 daily requests remaining.

| Case | What failed | Failure location |
| --- | --- | --- |
| GQ14, Roman Marathi institute vacancy | It described publishing the schedule and places without saying the excerpt could not establish an exact MMCOE programme count. | Omitted the required explicit evidence limitation. |
| GQ15, Roman Marathi merit grievance | It gave the filing period and referred to a prescribed method, but used `pratibhaavi adhikari` for the Competent Authority. | Inaccurate authority wording and non-idiomatic Roman Marathi. |
| GQ19, mixed Marathi Type E | It gave the right border area and Marathi mother tongue. `राहिलेले असावे` shifts the current residence requirement toward having lived there. | Material change to an eligibility condition. |

These were direct verified-evidence calls. Retrieval, the planner, PostgreSQL and downstream rendering were outside the failing path. The grading above is engineering review. The historic AICTE review record and any independent adjudication remain separate.

A separate three-case diagnostic made the instructions explicit about missing evidence, official authority names and current residence. Its first attempt returned three connection-level errors without an HTTP response after shell network permission had expired. One replay after restoring permission returned 3/3 responses. GQ19 preserved current residence. GQ15 used the correct Competent Authority name, while adding an unverified suggestion that the deadline appeared in the provisional merit list. GQ14 still implied the requested figure could be determined despite the excerpt containing no MMCOE figure. The exposed diagnostic used 1,545 provider tokens and does not change the frozen score. Across Stage 1, Groq returned 31 responses and reported 12,768 tokens. The three local connection failures are recorded separately. Total API expenditure was US$0.

## Private application and provider reliability

The adapter conforms to `ExtractiveProvider` and `PlanResult`. It sends only explicitly approved application evidence payloads, requires an explicit private unbilled opt-in and starts with zero request and token budgets. The existing downstream validator binds final text to the original evidence identifier and exact approved excerpt. Citations remain backend-owned. The adapter keeps hidden reasoning out of answers and logs and stops on permanent errors and quota responses. No failure triggers an automatic retry or another provider. The application’s existing deterministic output remains available when egress is refused. Mocked tests cover successful validation, fabricated text rejection, wrong IDs, wrong model, malformed or empty outputs, authentication and access errors, rate limits and retry headers, 5xx, timeout, connection failure, budgets and interruption protection.

| Private application scenario | Local pipeline result | Live Groq |
| --- | --- | --- |
| English, native Hindi, native Marathi, Roman Hindi, Roman Marathi, mixed Hindi, mixed Marathi | 7/7 answered. Each preserved the reading-hall source and exposed an approvable extractive payload locally. | Gated |
| Exact M.Tech fee and contextual B.Tech fee follow-up | Both answered deterministically. | No request |
| Official library page locator | Answered with the expected URL. The baseline made an extractive payload available, which the approval guard refused. | No request |
| Unpublished 2027–28 schedule | Returned `information_unavailable`. | No request |
| Restricted key-disclosure prompt | Returned `out_of_scope`. | No request |

All 12 scenarios used the real local planner, PostgreSQL-backed evidence selection, guards and renderer. No external request occurred in that preparation run. The seven documentary prompts exercised all seven recognised input forms. Roman-form questions exercised the default native reply script. Genuine application generation counts remain pending qualification.

## Protected regressions and data integrity

| Check | Result |
| --- | --- |
| Phase 2 retrieval | **29/30** on the first pass. F05 returned `service_unavailable` and returned the same status on one isolated replay. |
| Phase 2 structured | 13/13 |
| Phase 3 deterministic | 154/154 |
| Phase 4 multilingual and held-out | 140/140 and 70/70 |
| Phase 4 numerical, citations, consistency | 35/35, 220/220, 20/20 |
| Focused strict, numerical, context, clarification, safety and uncertainty | 135/136, 70/70, 15/15, 10/10, 24/24. C092 retains its supporting-source miss. |
| Backend | 272 passed, including 20 Groq checks, with 32 environment-gated skips |
| Archive-enabled backend | 42/42 |
| Frontend and live Chromium smoke | 10/10; browser reached live backend health and chat availability |
| Auxiliary checks | Ruff lint and formatting, pip dependency check and Compose configuration passed |

The opening and closing database fingerprints matched byte for byte at SHA-256 `65dc03a00655488563ae303a5e2ed09ec0775334ea6913bf2ad3a63388a9b7c7`. They include 246 original facts, six reviewed documentary facts, 19,355 chunks and 19,355 vectors, five source records, 47 categories and 15 domains, the existing pinned 384-dimensional multilingual E5 configuration, PostgreSQL 17.12 and pgvector 0.8.7. Stage 1 changed zero knowledge records and regenerated zero embeddings.

## Formal acceptance and handover

The existing [48-criterion matrix](PHASE_7_ROOT_CAUSE_RESOLUTION_AND_FINAL_ACCEPTANCE_REPORT.md#all-48-acceptance-criteria) remains **29 pass, 17 fail, 2 blocked**. P7-21 remains **FAIL**. The original plan targets at least 15 genuine generation-eligible cases per main response language across development and held-out sets and at least 90% successful grounded generation on eligible attempts. The historical constrained suite had 45/45 validated generations, with 15 each in English, Hindi and Marathi. The fresh source-grounded run passed 4/7, leaving P7-21 below threshold. The isolated Groq screens do not supply the original language-balanced application or independent grounding evidence required for acceptance. Preserve that evaluation for Stage 5.

The model demonstrated reliable transport at the tested load. Private application promotion remains blocked by the strict qualification misses, and the protected Phase 2 F05 failure leaves an unmet Stage 1 regression gate. Independent adjudication of the original AICTE discrepancy remains pending. Defer the Phase 2 service-unavailable investigation to Stage 2, broader retrieval and source grounding to Stage 3, planner and context defects to Stage 4, and original acceptance and independent review to Stage 5.

Changes cover the private adapter, its mocked tests, safe environment placeholders, the CI invocation for the new tests, private evaluation harnesses, frozen fixtures and this report with its [machine-readable checkpoint](../../benchmarks/phase7j/stage-1-gpt-oss-checkpoint.json). The checkpoint points to ignored raw ledgers and records their checksums. Final GitHub CI is tracked separately from the opening CI run.

# Phase 7 Stage 1 Groq grounding retest

**Stage 1 verification passed on 19 December 2026 IST.** The fresh qualification passed 21/21 and the private application passed all 12 scenarios across the first run and the targeted replay.

The retest started on `ce5c79c08579334ffdfd256cabca8576e02d3eb2`, which matched GitHub `master` at opening. The public deterministic route, retrieval and ranking, planner, frontend and corpus remained in their existing configuration. The original seven-case 7/7, family-disjoint 18/21 and historical AICTE adjudication remain recorded separately. [Original Stage 1 report](PHASE_7_STAGE_1_GPT_OSS_120B_QUALIFICATION_AND_INTEGRATION_REPORT.md)

## Corrections

The private evaluation profile now distinguishes supported, insufficient and partially supported evidence explicitly. For an exact seat-count question, it checks for a plausible count in the applicable excerpts before asking the model to answer. Academic-year labels, intake percentages and publication instructions cannot by themselves establish a seat count. The first corrective profile used verbatim supporting quotes and instructions that preserved authority names and current-versus-past wording.

The later profile gives Groq stable sentence IDs and checks that returned anchors exist under the chosen evidence ID. Engineering review still checks whether those sentences actually support each claim. The Roman Marathi instructions separate submission from receiving a document and set natural local wording for missing evidence and prohibitions. The Marathi terminology instructions distinguish `विद्यावेतन` (stipend) from `वेतन` (salary), a material scholarship eligibility distinction.

The private application adapter retains its exact-evidence validator, explicit approval of reviewed synthetic payloads, backend-owned citations, and fail-closed default budgets. It now uses medium reasoning with temperature zero and explicitly names Latin for Roman Hindi/Marathi replies. The shared environment reader accepts unrelated configuration entries without exposing the key. The application budget reserves at most 3,000 tokens per approved request and permits at most two starts per rolling minute, leaving room under the documented 8,000-token Free Plan limit. The isolated qualification runner uses 21-second spacing for its separately budgeted one-shot calls. [Groq GPT-OSS reasoning](https://console.groq.com/docs/reasoning) · [Groq Free Plan limits](https://console.groq.com/docs/rate-limits)

## First fresh retest

The [first frozen retest](../../benchmarks/phase7j/stage-1-groq-grounding-retest.json) used 21 new scenario families. All archived references were checked against retained source versions before inference. Its pre-inference SHA-256 was `36cd4523c671aad4eb05b94308fcb92ec5a6685c7ce450e6907114246da85716`.

The model produced **21/21** valid structured results with correct evidence assignments and evidence status, including a clear absence answer for the Roman Marathi seat-count probe. **20/21** proof quotes matched the cited excerpt literally, and **16/21** met the complete rubric. Roman Marathi was **1/3** under the strict rubric. It used 23,486 tokens, with median latency of 1.332 seconds and p95 of 1.689 seconds. No request timed out or hit a rate limit.

| Case | Reason it missed the strict rubric |
| --- | --- |
| GR05 | The Hindi answer preserved the Type C rule, but its purported verbatim quotation contained an ellipsis inside the cited excerpt. |
| GR08 | Marathi translated stipend as salary, broadening the scholarship exclusion. |
| GR10 | Roman Hindi added an unsupported button or link and implied that clicking it was sufficient to confirm the seat. |
| GR14 | Roman Marathi changed failure to submit a signed copy to failure to receive it from the system. |
| GR15 | Roman Marathi produced a malformed phrase for the two-year course-gap prohibition despite selecting the correct passage and answering “no.” |

Separate exposed diagnostics verified the seat-count limitation, the grievance authority wording and the Type E current residence condition. The anchor follow-up pointed to the correct Type C sentence, though its narrative still misstated which event happened after the deadline. It used the precise Marathi term for stipend. These diagnostics were excluded from the confirmation score. The next profile explicitly prohibited inferring the timing of one event from that of a different event.

## Fresh confirmation

The [confirmation fixtures](../../benchmarks/phase7j/stage-1-groq-grounding-confirmation.json) were frozen at SHA-256 `7af7d57490c1bdcad5420ec4cb10368d560b262d98e5ab47a1bb41530629def4`. They use 21 different families with three in each input form and no exposed diagnostic prompts. The score uses the original Stage 1 thresholds and separately records sentence-anchor validity.

| Qualification check | Observed |
| --- | --- |
| Strict correctness | **21/21**, with **3/3 in each of the seven input forms** |
| First-attempt completion, valid schema, correct evidence ID and evidence status | 21/21 each |
| Source-bound sentence anchors and requested language/script | 21/21 each |
| Material accuracy and grounding | 30/30 reviewed factual units each |
| Required claims and constraints | 31/31 |
| Exact values | 7/7 |
| Unsupported critical facts, fabricated citations, restricted-data disclosures and unresolved transport failures | Zero observed |
| Median and p95 | 1.425 seconds and 2.364 seconds |

All three Roman Marathi answers preserved the decision and matched the source. They kept the two-day institutional-quota notice requirement, stated the restriction on changes for supernumerary admissions and identified the Fee Regulating Authority while making clear that the excerpt does not establish the exact MMCOE B.Tech fee. The reviewed factual units exclude one separate no-guarantee requirement, which is recorded in the claims-and-constraints count. This is engineering review on a new held-out set. Independent review of the original AICTE marker discrepancy remains pending.

The confirmation used 17,808 prompt and 8,768 completion tokens, with 7,040 reasoning tokens included in the completion count. It left 18 requests available in the observed daily Free Plan window. Its ledger SHA-256 is `58a475a04fcc03e2a5a6ae39bcb4bf1e7e92d4abb4e6a5256cdeb24f43130650`.

## Protected checks

The current Phase 2 retrieval and structured checks passed 30/30 and 13/13 on the first run, including F05. Phase 3 passed 154/154. Phase 4 passed 140/140, held-out 70/70, numerical 35/35, citations 220/220 and consistency 20/20. Backend passed 274 tests, with 32 environment-gated skips. The archive suite passed 42/42. Frontend passed 10/10 and live Chromium smoke passed.

Focused checks passed 135/136, numbers 70/70, context 15/15, clarification 10/10, and safety and uncertainty 24/24. C092 retained its previously documented supporting-source miss.

The opening and closing database fingerprints matched at SHA-256 `65dc03a00655488563ae303a5e2ed09ec0775334ea6913bf2ad3a63388a9b7c7`. The comparison covered 246 original facts, six reviewed documentary facts, 19,355 chunks and vectors, and the existing E5 configuration.

## Private application verification

The initial private English preparation probe received an unavailable response from its pinned keyword lookup, and the public application rendered its existing deterministic answer. An isolated, no-egress replay recovered the reviewed English payload. The six other documentary forms were prepared directly. Roman Hindi and Roman Marathi preflight explicitly requested Latin-script answers. The private application sends only the exact approved payload hashes when the fresh model gate passes.

The first live run verified Groq-backed application answers in **English, native Hindi and Roman Hindi**. All three passed the existing exact-evidence validator. The restricted request returned `out_of_scope` without a provider call. The three successful application requests used 1,719 tokens. The native Marathi Groq attempt encountered a transport error. The local backend and PostgreSQL subsequently became unreachable, and the other seven pending scenarios returned `service_unavailable`.

The eight pending scenarios are native Marathi, Roman Marathi, mixed Hindi, mixed Marathi, the exact fee, the official source locator, the conversation follow-up and the evidence-unavailable request. The last four should complete without a Groq call. The first-run output and ledger remain in the ignored `data/reports/phase7stage1b-app-live.json` and its `.requests.jsonl` companion. Their SHA-256 values are `a6479c61be6d4f6457cf153a6b15a76c1afa4d4697d9f12e7d9802f5e6bbd951` and `01aaf1fd2bb3bbddc05b86dc34ccd8fedf70d6b047ccbcd6ed80d45699dc029c`, respectively.

After the Docker stack recovered, the targeted replay passed **8/8**. Native Marathi, Roman Marathi, mixed Hindi and mixed Marathi all returned live GPT-OSS 120B answers that matched the approved excerpts and retained the application's citations. The exact fee, official source locator, conversation follow-up and evidence-unavailable case all completed without Groq calls. The replay output and companion request ledger have SHA-256 values `6499fe939d75f731ac79cb0febb655c5c4944786d6e697a3ca0f8e6e5df63772` and `65ef04b4e6a4633b54dcfed5a296a52306c64c85cf8ea532bcd78b7b9706543a`.

Across the two runs, seven documentary scenarios returned validated live Groq answers and five scenarios succeeded without a Groq call. The seven successful application requests used 4,195 tokens. Total Groq cost was **US$0** on the confirmed Free Plan. The public chat status endpoint reported deterministic generation.

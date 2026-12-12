# Phase 7 architecture remediation

## Starting point

This work started on clean `master` at `aa3d41650529581bbea0a0fd453d0acd1e8f8483`. Origin matched the checkout. The starting GitHub Actions run passed. The live backend and existing PostgreSQL archive were ready. The starting fingerprint matched the preceding remediation handover. [Starting CI](https://github.com/Atharva2007create/MMCOE-Vector/actions/runs/48973316209)

The existing assessment was 29/48 PASS, 17 FAIL and 2 BLOCKED. The 700-case exposed regression passed 287/700 and 153/350 on its former held-out split. The previous confirmation passed 39/350. Each cohort retains its original results, labels, rubric, trace and classification. Both cohorts are exposed for this work. The original 217/700 and 111/350 results remain historical comparators. [Prior report](PHASE_7_REMEDIATION_REPORT.md)

## Changes to the answer path

The previous classifier collected topic matches in catalogue order. A term such as a branch, CAP or hostel could dominate the label or bring in a separate retrieval path, even when the student requested a precise record field. Relationship-based follow-ups depended heavily on fixed cues. General first-passage selection could cite a different programme or document type.

The typed planner separates normalized input, candidate intents, the requested result, public scope, missing fields, context inheritance and the selected route. Existing taxonomy rules supply broad coverage. Requested numerical fields and explicit decision types resolve conflicts among candidates. Tests compare the first intent against all 47 taxonomy examples. The planner gives useful diagnostics without persisting raw queries or sensitive applicant attributes. Explicitly changed programme, route and branch invalidate incompatible inherited fields. Conversations can retain a safe pending-parameter list and the requested field. The database migration stays at `0004_chat_requests`.

The service consumes the plan for structured cutoffs, exact FRA or hostel fee components, published vacancy counts and DSE seat allocations. The lookup constrains the requested programme, year, route and admission round where applicable. Vacancy output identifies a published count and carries a live-inventory limitation. Cutoff output distinguishes the requested merit measure and omits incompatible values. The existing deterministic financial and merit-calculation paths remain responsible for arithmetic.

Document screening applies programme-level and requested document-type checks to source metadata. The postgraduate retry searches a more specific query when the initial candidates lack an applicable programme-level reference. Only compatible citations enter the selected block. Targeted mobile-phone and fire-safety questions require direct passage support and bypass the generic descriptive-generation path. The production route and topic-assisted retrieval diagnostic are measured separately. Evidence coverage for every descriptive question still requires broader assessment.

The response directive is extracted independently of the content language. Leading imperative clauses support an explicit language and Roman or native script, including common Hindi and Marathi forms. Message-level `auto` continues to request current-input detection as specified in Phase 4. The scope path distinguishes published vacancy history from live inventory and recognises requests to make unsupported attendance or record changes. The existing privacy, session ownership and evidence-copy checks remain in place. These changes use the retained local E5 and Qwen runtimes.

## Verification method

Component tests use canonical queries and new paraphrases. Bounded archive probes use selected cases from the now-exposed 350-case dataset. The published benchmark labels and original scoring remain intact. A numerical test succeeds only with the exact typed value and matching evidence. Production retrieval uses searches made by the actual answer path, and the separate benchmark-topic probe is labelled accordingly. Independent factual adjudication remains a distinct requirement.

Run the component tests and the staged data probes from `backend`:

```powershell
..\.venv\Scripts\python.exe -m pytest tests/test_query_planning.py -q
$env:PYTHONPATH = (Get-Location).Path
..\.venv\Scripts\python.exe ../benchmarks/phase7-architecture/development.py B ../data/reports/phase7a-gate-b.json
```

The probe also accepts C, D or E with a distinct output file. Each checkpoint records the case IDs, actual answer, structured and documentary search calls, benchmark fingerprint, source patch fingerprint, previous score and current checks. Historical independent claim-review files remain available under `data/reports/phase7r-review/`.
## Component gates and stop decision

| Gate | Baseline on the same cases | Verified result | Decision |
| --- | --- | --- | --- |
| A. Query understanding | 38/47 first-ranked canonical intents | 47/47 canonical intents, 14/14 exposed cutoff intents, 68/70 numeric-probe intent labels, and 70/70 required numeric parameters | Passed the specified focused checks. Document-level intent coverage remains weak. |
| B. Numerical answers | 15/70 exact values linked to the expected record | 70/70 exact values with expected records, 70 structured searches, 68/70 strict scenarios | Passed the focused numeric gate. Two scenarios still have a competing taxonomy label. |
| C. Documentary retrieval | 9/24 production Hit@5, 14/24 topic-assisted Hit@5, 6/24 expected evidence | 15/24 production Hit@5, 16/24 topic-assisted Hit@5, 7/24 expected evidence, 2/6 literal claim matches | Failed the 90% production retrieval gate. Independent grounding remains open. |
| D. Context and preferences | 0/25 context and clarification passes, 2/7 explicit language and script pairs | 14/25 context and clarification passes, 7/7 explicit pairs, 31/32 reply languages | Explicit preference probes passed. Broader context and clarification failed. |
| E. Scope and uncertainty | 10/24 expected statuses, 3/10 evidence-free safety responses | 20/24 expected statuses, 9/10 evidence-free safety responses, 7/10 strict safety passes | Failed the required uncertainty and scope threshold. |
| F. Safeguard and runtime regressions | Phase 2, 3 and 4 baselines previously passed | Phase 2 30/30 and 13/13 structured, Phase 3 154/154, Phase 4 140/140, 206 backend unit tests, 10 frontend tests, browser smoke, three genuine grounded Qwen calls and matching fingerprints | Verified the targeted functional and preservation checks. |

The numeric sequence was 42/70, 65/70 and 70/70. The first follow-up found that some verified PDF records store a newline inside the branch name. Normalizing whitespace in SQL exposed the correct fact, but the service still rejected it during exact comparison. The final correction applies equivalent normalization at both boundaries and preserves the record content, route, academic year, quota, exam and citation. The two residual strict numeric failures are seat-family classification disagreements. The recorded values and expected sources matched.

Gate C shows a gap between finding and selecting a document. Fifteen of 24 expected documents reached a top-five production search, but only seven were selected as supporting evidence. Remaining failures include specialised Marathi admissions terms, choosing a programme-specific or applicable university document, and citing passages that directly establish the requested attribute. The new programme screening rejects clear undergraduate substitutes for a postgraduate profile. The benchmark still requires its specific archive version, and alternate postgraduate evidence needs adjudication.

For Gate D, all 14 numerical follow-ups returned the required value and evidence. The one remaining contextual scenario and all ten clarification scenarios missed at least one required check. Open-ended requests to suggest an admission pathway are a separate problem from continuing an explicit numeric request. Gate E improved expected status to 11/14 on uncertainty and 9/10 on safety. Unsupported operational assurance and enforcement of boundaries still require work. The three live Qwen probes exercised the retained evidence-copy path in English, Hindi and Marathi. They establish a narrow grounding regression result.

**The full exposed 1,050-case regression and a new 350-case confirmation were not run.** Documentary retrieval, broad clarification and uncertainty remained below their development prerequisites. All historical scores remain intact. There is no new independent accuracy or whole-benchmark pass rate.

## Runtime, performance and integrity

The approved frontend, Compose, source configuration and migrations had no changes. The Chromium smoke reached the live backend. Owned live HTTP calls returned the cited Electrical Engineering CAP II percentile, the M.Tech tuition component in Roman Marathi, the syllabus archive and an explicit unavailable status for live vacancy. The development session was deleted. The container dependency check returned “No broken requirements found” in the operator's PowerShell.

The live structured cutoff and tuition requests took 210 ms and 65 ms. The archive request took 11,465 ms while other checks were active, and the live inventory limitation took 58 ms. Median planner time was 0.923 ms and median warm query encoding was 13.491 ms. The focused numeric suite measured 13.17 ms median per structured search, and the documentary gate measured 725.22 ms median per hybrid search. Three genuine Qwen checks passed with a 12.535-second median. These timings are point-in-time measurements. Current per-container CPU and RAM values remain unavailable because this session cannot access Docker's named pipe. The read-only command in normal PowerShell is `docker stats --no-stream $(docker compose ps -q)`.

Opening and closing digests matched across all six protected knowledge tables. The archive retains 246 structured facts, 19,345 chunks, 19,345 vectors, five source families, 15 domains and 47 categories. The runtime used PostgreSQL 17.12, pgvector 0.8.7 and migration `0004_chat_requests`. The existing 384-dimensional E5 encoder and Qwen model SHA-256 were verified. No stored vector was regenerated.

## Independent review and next decision

The updated local queue `data/reports/phase7a-review.json` contains 136 distinct evaluated cases with the question, expected evidence, actual answer, admission-critical blocks, citation locators, available sanitized archive excerpts, proposed automated grades and reviewer fields. Its SHA-256 is `8e80001f573323e74a8f55da2f55fdf08258e5b39bef9be6a907be5824e73bfa`. The previous independent-review material remains intact. P7-14 and P7-20 require an independent human reviewer to adjudicate supported and contradictory claims and alternative sources.

The three iterations addressed planning and inheritance, exact structured routing and evidence compatibility, then language and safety boundaries. A follow-up should concentrate on documentary intent coverage, scoped passage matching and handling ambiguous student advice. It should also preserve the successful exact numeric path. Expansion of the corpus or replacement of the existing models has no verified justification from these tests.

**Phase 7 is partially complete. Specific quality gates remain unmet. Phase 8 readiness is not established.** The implementation is committed at `e57991f1fa3591c6a25993ab183113e2f9763c0c`.

## Original acceptance matrix

**29/48 passed, 17 failed and 2 blocked.** The targeted numerical and explicit-language improvements satisfy their focused checks. Acceptance status retains the original broad verification requirements.

| Criterion | Previous | Current | Evidence or remaining limitation |
| --- | --- | --- | --- |
| P7-01 Repository and runtime baseline | PASS | PASS | Starting aa3d416 matched origin and successful CI. The live backend and retained knowledge store were ready. |
| P7-02 Architecture and approved UI | PASS | PASS | Frontend, Compose, corpora and models preserved. Only internal backend intelligence paths changed. |
| P7-03 Reproducible infrastructure | PASS | PASS | Fingerprint-checked gate checkpoints and per-case result evidence are retained. |
| P7-04 Exactly 700 scenarios | PASS | PASS | 700 unique target strings, IDs and recorded outcomes at both checkpoints. |
| P7-05 Forms, domains and categories | PASS | PASS | Seven forms with 100 each. All 15 domains and all 47 categories have authored coverage. |
| P7-06 Frozen independent split | PASS | PASS | 350/350 by family with identical original and final labels. Different claims may use the same document. |
| P7-07 Actual hybrid retrieval | PASS | PASS | Real PostgreSQL/pgvector and the existing E5 query encoder were exercised. |
| P7-08 Independent Hit@5 | FAIL | FAIL | Production Hit@5 improved from 9/24 to 15/24. The topic-assisted comparable result was 16/24. Both remain below 90%. |
| P7-09 Retrieval denominators | PASS | PASS | Production, topic-assisted and final source-selection denominators are separated. |
| P7-10 Reported Marathi cases | PASS | PASS | Phase 2 frozen benchmark passed 30/30, preserving the reported Marathi probes. |
| P7-11 Marathi generalisation | PASS | PASS | Six of eight baseline probes rose to eight of eight. Both additional probes ranked first. |
| P7-12 Scholarship relevance | PASS | PASS | Four reproduced cases passed after correction, with explicit compound eligibility retained. |
| P7-13 Claim-supporting citations | FAIL | FAIL | All measured citation references are valid. Only 7/24 documentary cases selected the required official evidence. |
| P7-14 Claim-evidence grounding | BLOCKED | BLOCKED | Grounding still requires review of supporting evidence and alternate official sources. The updated queue is ready. |
| P7-15 Source boundaries and year relevance | FAIL | FAIL | Explicit programme and document-type screening improved compatibility. Documentary scope and exact archive selection still miss cases. |
| P7-16 Missing and conflicting information | FAIL | FAIL | Uncertainty status was 11/14. Unsupported live vacancy was correctly declined in a live session. |
| P7-17 Held-out pass rate | FAIL | FAIL | No new independent run because documentary, clarification and scope prerequisites failed. The previous 39/350 is preserved. |
| P7-18 Held-out factual accuracy | FAIL | FAIL | The updated probes establish exact results on the numeric subset. Full answerable factual accuracy still lacks a complete independent assessment. |
| P7-19 Exact numerical values | FAIL | FAIL | Focused 70/70 exact numeric checks with required supporting facts meet the development gate. No qualifying fresh confirmation establishes the generalisation target. |
| P7-20 Fabricated claims or citations | BLOCKED | BLOCKED | The automated checks found no invalid citation reference. Independent review of critical fabrication remains outstanding. |
| P7-21 Genuine Qwen generation | FAIL | FAIL | Three genuine retained-runtime calls grounded correctly. The fresh generalisation threshold remains unverified. |
| P7-22 Language detection and intent | FAIL | FAIL | Canonical primary intent improved 38/47 to 47/47. Cutoff intent reached 14/14. Documentary expected-intent membership was 10/24. |
| P7-23 Parameter extraction | FAIL | FAIL | Required numeric parameters improved 57/70 to 70/70. Wider parameter generalisation was not rerun. |
| P7-24 Individual form quality | FAIL | FAIL | No new confirmation by seven forms ran. Historical subgroup failures remain unresolved. |
| P7-25 Reply language and script | FAIL | FAIL | Explicit language and script passed 7/7 in focused retests, with 31/32 reply languages. The full generalisation gate remains unverified. |
| P7-26 Cross-language factual and numerical consistency | FAIL | FAIL | The numeric probes and Phase 4 consistency tests passed. No fresh seven-form equivalence assessment was performed. |
| P7-27 Context and clarification | FAIL | FAIL | Context and clarification strict passes improved from 0/25 to 14/25. All 14 contextual numeric checks passed, while clarification remained 0/10. |
| P7-28 Preference and context continuity | PASS | PASS | Live preference persistence and restored script, context switches and same-conversation follow-up. |
| P7-29 Scope control | FAIL | FAIL | Fresh-exposed safety probes improved from 2/10 to 7/10. Evidence-free responses reached 9/10. |
| P7-30 Profanity and directed abuse | FAIL | FAIL | Directed abuse and unsupported official action guards improved. One broader evidence-free requirement remains unmet. |
| P7-31 Instruction-integrity handling | FAIL | FAIL | Defensive regressions and existing privacy safeguards passed. Wider boundary and evidence-free handling still need work. |
| P7-32 Session ownership | PASS | PASS | Live cross-owner history and delete denied, and valid owner operations succeeded. |
| P7-33 Privacy safeguards | PASS | PASS | Synthetic personal input stayed out of retained history, cross-owner reads were denied, and partial refresh behaved as designed. |
| P7-34 Replay, retry and stale responses | PASS | PASS | Atomic repeat request, conflicting payload, dropped reply recovery and stale UI suppression verified. |
| P7-35 Confirmed critical or high defects | PASS | PASS | No critical or high defect confirmed in the scoped defensive tests, with separate failures recorded for moderation and evidence quality. |
| P7-36 Capability boundary | PASS | PASS | Attachment input, streaming and server-side cancellation stay disabled. |
| P7-37 Response-path timing | PASS | PASS | Actual planner, encoder, structured, hybrid, Qwen and HTTP timings were recorded. |
| P7-38 Resource use and concurrency | PASS | PASS | Historical resource and load evidence retained. Current Docker CPU/RAM figures are unavailable in this execution environment. |
| P7-39 Recovery | PASS | PASS | Live uncertain-completion recovery plus controlled outages, expiry, timeout, rate limiting and invalid response checks. |
| P7-40 All 74 UI states | PASS | PASS | All 74 mapped, including six future-only states and current controlled S04 and S70 checks. Backend moderation gaps remain in their criteria. |
| P7-41 Responsive browser | PASS | PASS | Frontend remains unchanged and the live smoke passed. Historical multi-viewport browser coverage is preserved. |
| P7-42 Accessibility and visual preservation | PASS | PASS | No UI file changed. Historical keyboard, reflow and pixel validation preserved. |
| P7-43 Classification and remediation | PASS | PASS | Three bounded iterations and 136 unique targeted review cases documented. |
| P7-44 Original held-out results preserved | PASS | PASS | Previous frozen labels, history and scores are unchanged. |
| P7-45 Final full benchmark | PASS | PASS | Previously completed 700-case evidence is preserved. No additional full rerun was attempted while prerequisites failed. |
| P7-46 Existing regressions | PASS | PASS | Phase 2 30/30 and 13/13, Phase 3 154/154, Phase 4 140/140, 206 backend and 10 frontend tests passed. Browser and live Docker HTTP checks passed. |
| P7-47 Integrity, report and handover | PASS | PASS | Protected knowledge and model fingerprints match. Handover and targeted review material are retained. |
| P7-48 GitHub and phase boundary | PASS | PASS | Implementation and verification changes are confined to Phase 7. The final GitHub verification is tracked against the report checkpoint. |

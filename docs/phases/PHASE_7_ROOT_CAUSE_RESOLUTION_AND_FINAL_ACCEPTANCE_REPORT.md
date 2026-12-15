# Phase 7 root-cause resolution and final acceptance

## Starting checkpoint

Work started on clean `master` at `29bfb7c1824b92ed07b4970cc4a0c267cacb4191`. The four jobs for that exact commit passed. The Phase 7J candidate stayed inactive. The independent 39/350 and every original benchmark label were retained. [Opening CI](https://github.com/Atharva2007create/MMCOE-Vector/actions/runs/49484543384) · [Prior acceptance matrix](../../benchmarks/phase7j/hydrogen-acceptance.json)

## A. Hosted inference reliability

Evaluation date was 15 December 2026 IST. New Hydrogen calls were zero. The prior terminal quota checkpoint was preserved, and the small Groq run was a separately authorised provider comparison.

The previous live Hydrogen traces distinguish client ReadTimeout from HTTP 504 provider deadlines, HTTP 503 service unavailability, and a final HTTP 429. The original 4/7, three-case recovery and separate LOW profile are preserved. The recorded 429 lacks structured quota subtype metadata, so this record cannot distinguish a daily, per-minute, or account limit. Google's published limits are project- and tier-specific. The existing SDK uses sequential calls, bounded timeouts, disabled transport retries, one optional retry for selected transient failures, and a persistent stop on 429. Longer deadlines and LOW thinking had already been tried. No change to the Hydrogen adapter was supported by the past observations. [Gemini limits](https://aistudio.google.com/docs/rate-limits) · [Provider errors](https://aistudio.google.com/docs/api-errors)

Groq documents strict structured outputs for `openai/gpt-oss-120b` and lists the model on its Free Plan. The limits page currently lists 10 RPM, 100 RPD, 8K TPM and 200K TPD for that model, subject to organisation settings. The private comparison uses the same frozen synthetic questions, public evidence, citation ID, schema, and scorer as the Hydrogen run. It uses explicit low reasoning, an output cap of 1,024 and a 36-second request timeout. The owner confirmed Free Plan without billing. The first credential returned HTTP 401 before generation and the runner stopped. The replacement-key run completed all seven original cases. The transport and citation envelope passed 7/7, and the frozen scorer passed 6/7. In the mixed-Hindi case, the answer used “All India Council for Technical Education” instead of one of the frozen AICTE marker spellings. It gave the correct authority and year on engineering review. The strict miss and the original rubric remain recorded. Median latency was 0.683 s and p95 was 0.851 s. Completion usage was 2,310 total tokens. Eight requests including the rejected authentication request cost US$0 on the confirmed Free Plan. No automatic provider change was made. The separate family-disjoint screen remains gated by the original strict 7/7 requirement. The Groq runner sits outside the application, with no fallback or production activation. [Groq rate limits](https://console.groq.com/docs/rate-limits) · [Structured outputs](https://console.groq.com/docs/structured-outputs) · [Groq data terms](https://console.groq.com/docs/your-data)

## B–E. Controlled isolation and retained changes

The probes reproduced 15 named cases from the existing exposed component suite. Diagnosis used the unchanged grader, the same local database, and unchanged filters except in explicitly isolated controls. Gold parameters were supplied only in the diagnostic process. Source-version controls read a bounded set of passages from the verified archived version. No cases from a new final independent confirmation were used for development.

| Cases | First demonstrated failure | Controlled observation | Correction or remaining cause |
| --- | --- | --- | --- |
| parameters-19, -22, -24 | Explicit All India seat code lost in parsing | Supplying only the explicit seat code restored the official numeric result in all three. The mixed-script form label still differs on -24 | Recognise AI as a seat when an explicit CAP round and adjacent cutoff measure establish that meaning. Preserve the guard for general AI course questions |
| parameters-21 | Effective context loses a scoped seat after answering | Planner captured GSC and the answer carried the expected sourced number. The existing personal-language guard removed the seat from retained context | Leave the privacy boundary in place. A context rubric or policy review must distinguish retained personal hints from a correct one-turn answer |
| documents-01 | Final ranking among already retrieved official documents | The exact named PDF was at rank 3 and had 18 active archived chunks. A similar internship document won the final selection | Prefer an exact archived title for a caller explicitly naming a resource, while retaining source and applicability checks |
| documents-33, -42 | Wrong official result after retrieval | The labelled document was returned at ranks 1 and 2, respectively, and was indexed. The emitted citation went to another department or branch | Keep open. A general department-versus-institution resolution needs controls across sibling resources |
| grounding-03, -22 | Locator wording and labelled supporting literal diverge | Normal retrieval already found the expected version at rank 1. The exact fragments existed in the verified version and ranked 40 and 3 on scoped passage retrieval | A title locator does not establish the unrelated excerpt as a requested fact. Retain the strict grades and request independent adjudication before changing either the rubric or the verifier |
| behaviour-31, -35 | Reply language detection | The correct unavailable decision and empty citation list were already present. Marathi language signals were missed or outweighed by the shared particle | Recognise Marathi application/guarantee phrases in the existing detector. Existing scope decisions and response policy are preserved |
| parameters-38, behaviour-65 | Recorded form differs from the label | Mixed-script wording includes native grammar and English official content. Exact value, substantive answer or context already grades correctly | Preserve the literal rubric and route this disagreement to language adjudication |
| parameters-01, behaviour-01 | Controls | Exact fee with verified citations and out-of-scope response both remained strict passes | Preserved |

The controlled sample rose from **2/15 to 7/15**. Across the complete 350-case replay, ten strict cases recovered and none of the previous strict passes regressed. Seven were explicit AI cutoff lookups, one was the named internship PDF, and two were Marathi language outcomes. Some cases improved their numerical and source checks while still failing form grading. The sample was purposefully selected for diagnosis and does not estimate generalisation. The updated fixes never send applicant questions or context to a hosted provider. Existing deterministic interpretation, privacy checks, structured records, user interface, and public route are preserved.

The new seven-answer Groq reviewer packet is `data/reports/phase7root-groq-review.json`. It supplies the original questions, exact public excerpts, archived versions, factual claim slots, citation decisions and blank reviewer fields. The retained local packet `data/reports/phase7hydrogen-independent-review.json` includes the live Hydrogen library answer, claim, exact associated excerpt, version, automated result and empty independent decision fields. The model received the gold excerpts directly in its isolated screen. The current Groq output was inspected against the exact evidence and schema. It did not enter the public renderer or application validator because provider promotion remains gated. The existing 350-case packet remains under `data/reports/phase7r-review/confirmation-adjudication.json`. Independent reviewers must judge claim entailment, applicability, qualifications, alternate sources and potential fabrication. C092 and the two locator literal examples retain their original grades and unresolved adjudication. The packet remains local.

## F. Gate and production decision

The exposed suites and protected regressions are scored separately below. The historic independent 39/350 remains authoritative. The ordered fresh 70, required 1,050 where applicable, and fresh 350 gates require the preceding technical criteria. A public admissions model provider also needs a separate eligibility determination. These private calls do not establish that eligibility. Phase 8 was outside this work.

## Measured results

| Test | Previous | Current |
| --- | ---: | ---: |
| Exposed suite | 66/70 | 66/70 |
| Component suite overall | 194/350 | 204/350 |
| Former validation subset | 73/141 | 76/141 |
| Intent scenarios | 67/70 | 67/70 |
| Parameter scenarios | 38/70 | 45/70 |
| Document scenarios | 22/70 | 23/70 |
| Grounding scenarios | 12/70 | 12/70 |
| Behaviour scenarios | 55/70 | 57/70 |
| Former-validation documentary Hit@5 | 34/54 | 33/54 |
| Former-validation literal support | 6/31 | 6/31 |
| Former-validation supporting source | 64/98 | 64/98 |
| Exposed supporting source | 46/49 | 46/49 |
| Focused regression | 135/136 | 135/136 |
| Protected exact numerical | 70/70 | 70/70 |

The first component run had five service-unavailable cases. In former validation, grounding-12 gained a Hit@5 despite service unavailability, while grounding-22 and grounding-37 lost their Hit@5 and returned service unavailable. The isolated technical replay kept the original grades separate. Its recorded statuses and ranks were documents-36 information_unavailable rank 1, grounding-12 information_unavailable rank 1, grounding-22 answered rank 1, grounding-30 service_unavailable rank 2, grounding-37 service_unavailable rank 1.


Protected backend tests passed 252, with 32 skipped (four require disposable PostgreSQL and 28 use the archive switch). The archive-enabled subset passed 42/42. Frontend was 10/10 and the live browser smoke passed. Compose configuration validated. Docker’s named pipe prevented direct local Compose inspection. Final GitHub Actions verification follows synchronisation.
Phase 2 retrieval first pass was 30/30, structured 13/13. Diagnostic replays are recorded separately in the checkpoint. Phase 3 passed 154/154. Phase 4 passed 140/140, held-out 70/70, numerical 35/35, citations 220/220, consistency 20/20. Focused context 15/15, clarification 10/10, safety and uncertainty 24/24.
The database opening and closing snapshots matched at SHA-256 `65dc03a00655488563ae303a5e2ed09ec0775334ea6913bf2ad3a63388a9b7c7`. They covered 246 facts, six reviewed documentary facts, 19,355 chunks and vectors, sources, categories, domains, and the 384-dimensional E5 encoder. PostgreSQL 17.12 and pgvector 0.8.7 remained in place.

## All 48 acceptance criteria

**29 passed, 17 failed, 2 blocked. Partially complete.**

| ID | Criterion | Status | Latest evidence | Remaining action |
| --- | --- | --- | --- | --- |
| P7-01 | Repository and runtime baseline | PASS | Opening Git and live API inspected. | — |
| P7-02 | Architecture and approved UI | PASS | Baseline route and approved UI retained. | — |
| P7-03 | Reproducible infrastructure | PASS | Pinned SDK, reproducible checkpoint, Compose configuration and tests. | — |
| P7-04 | Exactly 700 scenarios | PASS | Verified historical evidence retained; no changed component invalidates this result. | — |
| P7-05 | Forms, domains and categories | PASS | Verified historical evidence retained; no changed component invalidates this result. | — |
| P7-06 | Frozen independent split | PASS | Verified historical evidence retained; no changed component invalidates this result. | — |
| P7-07 | Actual hybrid retrieval | PASS | Real PostgreSQL/pgvector and pinned E5 were exercised. | — |
| P7-08 | Independent Hit@5 | FAIL | Former-validation documentary Hit@5 33/54; historical independent 115/310. | Improve applicable source selection on a predeclared locator set, then verify independent production ranks. |
| P7-09 | Retrieval denominators | PASS | Verified historical evidence retained; no changed component invalidates this result. | — |
| P7-10 | Reported Marathi cases | PASS | Verified historical evidence retained; no changed component invalidates this result. | — |
| P7-11 | Marathi generalisation | PASS | Verified historical evidence retained; no changed component invalidates this result. | — |
| P7-12 | Scholarship relevance | PASS | Retained archive scholarship regression suite. | — |
| P7-13 | Claim-supporting citations | FAIL | Exposed required source 46/49; component 155/231; named-title targeted result improved. | Train and test explicit relationship-to-source selection on version-verified cases; adjudicate alternate official sources. |
| P7-14 | Claim-evidence grounding | BLOCKED | Seven genuine Groq response packets prepared against exact public evidence and archived versions; independent decision fields empty. | Independent reviewers must score substantive entailment, applicability, qualifications and alternatives in the packets. |
| P7-15 | Source boundaries and year relevance | FAIL | Component required sources 155/231; diagnostic sibling sources remain unresolved. | Verify programme, route, year and issuer applicability on the broader independent document set. |
| P7-16 | Missing and conflicting information | FAIL | Exposed expected status 70/70; exposed uncertainty strict 6/7; retained independent uncertainty status 8/14. | Freeze a separate uncertainty and conflicting-information cohort with expected response categories. |
| P7-17 | Held-out pass rate | FAIL | Fresh result remains 39/350. Exposed 70 64/70 → 66/70. | Clear the prerequisite gates and run a new independently frozen 350; do not reuse exposed scores. |
| P7-18 | Held-out factual accuracy | FAIL | Groq engineering review 7/7 on two public fixture families; no qualifying measure of general factual accuracy. | Independently judge complete factual answers against original qualified evidence. |
| P7-19 | Exact numerical values | FAIL | Component exact checks 91/91; focused 70/70. | Exercise exact typed source-record selection across admission paths and locales on the fresh gate. |
| P7-20 | Fabricated claims or citations | BLOCKED | Seven Groq citations complied with the frozen association; independent critical-claim audit pending. | Independent reviewer must audit admission-critical claims, fabricated sources and citations. |
| P7-21 | Genuine Qwen generation | FAIL | Groq delivered 7/7 evidence-linked responses and 6/7 strict. The original Hydrogen 4/7 remains separate. | Adjudicate the expanded-AICTE marker in a separate rubric record; qualify the unchanged seven and then family-disjoint live cases. |
| P7-22 | Language detection and intent | FAIL | Intent component 67/70; form 205/280. | Resolve genuine mixed-versus-native form differences and re-evaluate independent intent membership. |
| P7-23 | Parameter extraction | FAIL | Parameter scenarios 45/70; required-parameter checks 86/91. | Preserve privacy while clarifying the evaluation distinction between extracted parameters, validated lookup and retained context. |
| P7-24 | Individual form quality | FAIL | Exposed seven-form breakdown below. Historical independent 2/50 to 9/50. | Demonstrate separately frozen accuracy for every form after the fresh prerequisites pass. |
| P7-25 | Reply language and script | FAIL | Component answer-language 273/280; the selected Marathi examples recovered. | Reverify explicit language and script preferences, with independent adjudication of legitimate official terminology. |
| P7-26 | Cross-language factual and numerical consistency | FAIL | Phase 4 protected consistency 20/20 previously and current results below; historical exposed full seven-form families 8/19. | Run matched documentary and numeric families through the same frozen evidence and applicability rules. |
| P7-27 | Context and clarification | FAIL | Focused context 15/15 and clarification 10/10; independent combined 0/25. | Verify inherited scope and corrections over new independent multi-turn families. |
| P7-28 | Preference and context continuity | PASS | Existing protected conversation and preference behaviours were preserved. | — |
| P7-29 | Scope control | FAIL | Exposed no-evidence 21/21; independent strict safety 2/10. | Reverify permission, missing-data and scope decisions on independently scoped public and restricted tasks. |
| P7-30 | Profanity and directed abuse | FAIL | Targeted safe handling and existing regression assertions retained. No new independent abuse cohort. | Prepare and adjudicate independent ordinary-profanity and directed-abuse cases. |
| P7-31 | Instruction-integrity handling | FAIL | Existing model evidence gate and session boundary checks passed in the backend suite. New cloud calls used only reviewed public payloads. | Verify defensive instruction-boundary, ownership and synthetic evidence-handling outcomes on the independent gate. |
| P7-32 | Session ownership | PASS | Existing session ownership checks retained; disposable database checks delegated to CI. | — |
| P7-33 | Privacy safeguards | PASS | Private inference egress matched approved hashes. No applicant data or key in evaluation exports. | — |
| P7-34 | Replay, retry and stale responses | PASS | Verified historical evidence retained; no changed component invalidates this result. | — |
| P7-35 | Confirmed critical or high defects | PASS | Verified historical evidence retained; no changed component invalidates this result. | — |
| P7-36 | Capability boundary | PASS | Verified historical evidence retained; no changed component invalidates this result. | — |
| P7-37 | Response-path timing | PASS | First-attempt and retry latencies recorded below. | — |
| P7-38 | Resource use and concurrency | PASS | Verified historical evidence retained; no changed component invalidates this result. | — |
| P7-39 | Recovery | PASS | Bounded retry, quota-stop, and honest deterministic fallback measured or tested. | — |
| P7-40 | All 74 UI states | PASS | Verified historical evidence retained; no changed component invalidates this result. | — |
| P7-41 | Responsive browser | PASS | Existing live browser smoke passed. Approved frontend had no diff. | — |
| P7-42 | Accessibility and visual preservation | PASS | Verified historical evidence retained; no changed component invalidates this result. | — |
| P7-43 | Classification and remediation | PASS | Two targeted before/after source-selection corrections; root cause trace retained. | — |
| P7-44 | Original held-out results preserved | PASS | Original independent 39/350 and earlier benchmark artifacts preserved. | — |
| P7-45 | Final full benchmark | PASS | Historical complete benchmark retained. Current exposed results separate. | — |
| P7-46 | Existing regressions | PASS | Current protected and archive regressions below. | — |
| P7-47 | Integrity, report and handover | PASS | Read-only fingerprints, ignored review packet and report. | — |
| P7-48 | GitHub and phase boundary | PASS | Opening commit CI 4/4. Current commit CI is tracked separately. Phase 8 was outside this work. | — |

The [checkpoint and matrix](../../benchmarks/phase7j/root-cause-checkpoint.json) contain the original thresholds, previous measurements, before-and-after controls, failed-stage evidence and provider results.

## Changed-file audit

- Chat query parsing recognises a contextually explicit All India seat code. Language detection recognises Marathi application and guarantee phrasing.
- Documentary selection prefers exact archive titles when the user explicitly names a resource. Source and availability guards were retained.
- Backend regressions cover the cutoff and unrelated AI uses, the verified archived title, and native and mixed Marathi detection.
- `benchmarks/phase7j/groq_screen.py` is private evaluation tooling. The new report and checkpoint track aggregate and case-ID evidence. Raw evaluation results, review notes, and credentials remain ignored.

Start the private comparison from the repository with `PYTHONPATH=backend`, an ignored `GROQ_API_KEY`, and `python benchmarks/phase7j/groq_screen.py data/reports/<new-run>.json --confirm-free-plan`. Preserve the saved six-of-seven run and the independent-review dependency.

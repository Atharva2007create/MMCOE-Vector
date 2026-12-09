# Phase 3 — Evidence-grounded admissions chat

## Baseline and preservation

Started on clean `master` at `908ca998f5c69222afec2524732ae7acda567d42`. The remote matched and Phase 2 CI passed. The live PostgreSQL database was at `0002_knowledge` with 246 facts and 19,345 active chunk vectors. The additive `0003_chat` migration was applied to that database. Fingerprints matched for the structured facts, chunks and vectors before and after migration. The live integrity query continued to report zero invalid evidence links and zero active quarantined paths. [Phase 2 closure CI](https://github.com/Atharva2007create/MMCOE-Vector/actions/runs/48102117499)

## Architecture and provider

```mermaid
flowchart LR
    A[Typed chat request] --> B[Ownership and input validation]
    B --> C[Scoped conversation context]
    C --> D[Canonical intents and parameters]
    D --> E[Phase 2 exact or hybrid retrieval]
    E --> F[Authority, scope and citation validation]
    F --> G[Deterministic calculations and rendering]
    G --> H[Typed answer and permitted history]
```

The backend uses the canonical 15 domains and 47 categories. It keeps programme, branch, cycle, route and exam context for follow-ups. Sensitive inputs such as merit, category and income are ephemeral. Raw prompts are never stored. Persisted history contains eligible assistant responses only.

The active provider is the local deterministic evidence renderer. It emits only validated structured records or labelled official excerpts. The optional Gemini adapter uses the Google Gen AI SDK with schema-constrained output, explicit timeout and one transport attempt. Gemini is gated out for this application because the intended audience includes people under 18. Google places additional restrictions on personal information in unpaid services, regional availability and the use of paid services in listed regions. No external generation call was made, no model ID was selected and billing was never enabled. The optional Ollama adapter uses a fixed loopback endpoint with local-only configuration. No Ollama service was reachable or licensed local model selected during verification. [Gemini terms](https://ai.google.dev/gemini-api/terms) · [Google Gen AI SDK](https://googleapis.github.io/python-genai/) · [Ollama Generate API](https://docs.ollama.com/api/generate)

A compatible provider can order server-approved evidence blocks through `GenerationProvider`. The versioned instructions and schema restrict output to evidence identifiers. Unknown or duplicate IDs and extra fields are rejected. The server derives answer text and cited facts independently of provider output. With the default settings, all requests use deterministic rendering.

## API and development

- `POST /api/v1/chat/conversations` creates an anonymous session and returns a bearer token once.
- `POST /api/v1/chat/conversations/{id}/messages` accepts a JSON message and optionally an input-language hint, with the bearer token.
- `GET /api/v1/chat/conversations/{id}/messages` returns the permitted assistant history.
- `DELETE /api/v1/chat/conversations/{id}/context` clears both history and context.
- `DELETE /api/v1/chat/conversations/{id}` deletes the session and its history.
- `GET /api/v1/chat/status` reports database availability and generation configuration.

The request body is capped at 8,192 bytes, the message at 1,500 characters, and each message performs at most eight retrieval calls. Session credentials are stored as SHA-256 hashes. Expiry is enforced on access, with expired rows removed when creating sessions. Configurable history and per-peer request limits are stored in PostgreSQL. The logs record intent codes, service outcomes, elapsed time and counts without raw prompts or tokens.

In a live API smoke test, posting `{"message":"B.Tech fees for 2026-27"}` to an owned conversation returned `answered` with cited values of INR 117,826 tuition, INR 17,674 development and INR 135,500 approved academic fee. The follow-up `{"message":"What about 2025-26?"}` returned the verified INR 121,000 total with a citation for the requested year. The 2026–27 academic and hostel totals combined to INR 255,500 including the listed refundable deposit. The 2025–26 DSE CAP Round 1 GOPEN Computer Engineering percentile was 91.90. An availability question for today's hostel inventory returned `information_unavailable` without citations.

Run `python -m app.chat.evaluate` from `backend` with the existing PostgreSQL and Phase 2 model cache available. The report is written to ignored `data/reports/phase3-evaluation.json`. Use the same existing Compose volume, with the optional host-port override if using Windows Python. Phase 3 adds read-only mounts for source configuration and the existing model cache. An ordinary Compose startup upgrades to `0003_chat`. Avoid volume recreation.

## Evaluation and caveats

The evaluation contains 154 distinct scenarios across seven groups. The original 47 taxonomy cases serve as a separate intent probe. The acceptance counts distinguish measured deterministic checks from unavailable generation-provider testing. The prior Phase 2 exact structured and unpublished future-CAP checks passed 13/13 and 18/18 on the migrated database. The local browser smoke passed with the live backend. The final software and CI verification are recorded separately from generation quality.

The deterministic evaluation checkpoint passed **152/154** scenarios, including **99/100** held-out and **53/54** development cases. The checks passed 34/34 exact amount assertions, 42/42 expected intent checks and 47/47 separate canonical intent probes. Both misses were requests for the central library reading hall source. The source criterion requires the expected official page even when a related institutional document is returned. The 20 missing-information and 20 security cases passed. Median scenario latency was 17.8 ms across all groups, including short requests resolved without retrieval. This harness evaluates categorical status, expected source and exact amount as applicable. Live claim-level LLM accuracy and broad parameter-extraction accuracy remain unmeasured.

The local full backend run passed 67 tests on a disposable PostgreSQL database with pgvector. A subsequent targeted rerun passed all 11 chat unit tests after the final document-scope guard. Ruff, Compose configuration and the live browser smoke passed. Native Docker Engine access was denied in the agent session. PostgreSQL was reachable over the existing localhost binding, so the schema, live contract and integrity checks ran directly.

The chatbot computes exact fee and merit differences and returns comparable official intake and placement observations where available. A historical cutoff difference is informational. Current-cycle scholarship entitlement, cumulative awards and other unpublished amounts require official confirmation. Archived scholarship passages can guide verification, but the backend cannot safely compute unconditional award amounts. General admission excerpts and extracted checklist items require broader applicability review. The existing 2027–28 CAP and fee gaps and route-specific working-professional fee gap remain in force.

## Phase 4 handover

Use `app.chat.query.understand`, the typed `Context` and `Parameters`, and the `Answer` and `Citation` contracts. Keep the fact renderer, scope checks and source authority ahead of any future answer-language layer. Existing multilingual retrieval and Unicode inputs are available. Deterministic answers remain English and requested or detected input-language metadata is separate. The Phase 2 sports and admission enquiry misses in native Marathi remain documented. Future multilingual work requires explicit authorization.

## Targeted remediation checkpoint

Started from clean `master` at `9b121cb98e7fabbe37ed3838485175d735c95511` with **42/48** acceptance criteria and matching GitHub Actions success. The software checkpoint at `92b95da` verifies **43/48 (89.58%)** against the acceptance baseline and passed GitHub Actions. Phase 3 remains partially complete. [Baseline GitHub Actions run](https://github.com/Atharva2007create/MMCOE-Vector/actions/runs/48116361139) · [Software checkpoint run](https://github.com/Atharva2007create/MMCOE-Vector/actions/runs/48232300730)

- **Document evidence.** In both library cases, the original hybrid result ranked a departmental library first. The central library page was second with a chunk that omitted the requested reading hall. The old title or token check accepted the related departmental result. With a requested attribute, the service can also search official MMCOE passages by keyword and requires documentary support for the requested subject and attribute in the excerpt. The official library passage confirms the reading hall during examinations. The separate library-wide seating figure cannot establish reading-hall capacity. Requested years must match, and live availability requires confirmation. Applicable passages already marked conflicting produce a conflict response.
- **Qualification and candidature.** Archived 2026–27 CET Cell passages support marks checks for the first-year B.Tech PCM, DSE diploma, M.Tech degree and MBA degree pathways. Outcomes distinguish the standard threshold, possible Maharashtra concessions and insufficient marks. Candidature guidance cites Types A–E and All India. Preliminary assessment is limited to explicit All India nationality and a supported Type B combination. Subject, exam, qualification and other candidature conditions can still require official verification. Historical cutoff comparison remains independent.
- **Scholarships.** The archived technical-education Rajarshi EBC/EWS scheme for 2025–26 supports published income and CAP checks and component-based Decimal examples. An example applies the relevant published percentage to hypothetical tuition and examination fees and leaves the payable fee unchanged. Actual awards, other schemes and current-cycle scheme rules remain unverified. There is no assumed award stacking.
- **Checklists.** The 2026–27 CET Cell brochure supports domestic CAP application checklists for B.Tech, DSE, M.Tech and MBA with verified candidature and category additions. Conditional proofs carry their scope and stage. Institute-level and ACAP checklists, programme-specific reporting and unsupported additional claims still need separate official evidence.
- **Privacy.** Candidature and other sensitive parameters remain outside stored context and applicable answer history. The optional provider is skipped for personalised assessment blocks and requests containing sensitive extracted attributes.

Original deterministic evaluation passed **154/154** (development **54/54**, original held-out **100/100**). Exact monetary assertions passed **34/34**, intent scenarios **42/42**, missing-information **20/20** and security **20/20**. The frozen supplemental archive suite passed **12/12** with active evidence and citation identifier, URL, page and section checks. Run it from `backend` with `MMCOE_ARCHIVE_VALIDATION=1` and `python -m pytest -q tests/test_published_guidance.py`. The full local backend suite passed **74 tests** against a disposable PostgreSQL database. Ruff, frontend unit tests (**3/3**), Compose configuration and the live browser health smoke passed. Phase 2 exact structured checks passed **13/13** and future-CAP checks **18/18**.

The original live database is at `0003_chat`. All **246 facts, 19,345 chunks and 19,345 vectors** retain their Phase 2 fingerprints. The original PostgreSQL volume and embedding model were reused.

## Local generation pilot

The authorised pilot uses Qwen2.5-1.5B-Instruct Q4_K_M, Apache-2.0, revision `91cad51170dc346986eccefdc2dd33a9da36ead9`, with portable llama.cpp `b13093`. The 1,117,320,736-byte model matched SHA-256 `6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e`. The Windows host has a Ryzen 5 7520U with eight logical processors and 15.24 GiB RAM. The pilot uses four CPU threads, a 2,048-token context, one slot and a loopback-only endpoint. Individual eligibility checks stay deterministic. Gemini remains gated by its intended-audience terms. No billing or hosted inference was used. [Qwen model and licence](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF) · [llama.cpp release](https://github.com/ggml-org/llama.cpp/releases/tag/b13093) · [Gemini terms](https://aistudio.google.com/docs/terms)

The provider is opt-in through `LLM_PROVIDER=llama_cpp`, `LLM_ENABLED=true` and `LLM_MODEL=qwen2.5-1.5b-instruct-q4_k_m`. Use these settings in the native Windows backend with the server listening on its Windows loopback interface. Docker Compose continues to use deterministic rendering by default. The pilot was run with this command from the repository root and stopped after evaluation.

```powershell
$pilot = 'data/processed/phase3-generation'
& "$pilot/llama-b13093/llama-server.exe" --model "$pilot/qwen2.5-1.5b-instruct-q4_k_m.gguf" --alias qwen2.5-1.5b-instruct-q4_k_m --host 127.0.0.1 --port 8088 --n-gpu-layers 0 --parallel 1 --ctx-size 2048 --threads 4 --no-webui
```

Run `python -m app.chat.live_evaluate` from `backend` with the server up and the retained knowledge database available. The 30-case set separates 18 generation opportunities from 12 deterministic safety, personalisation and missing-information checks. A validated model response must reproduce an entire approved extract with its matching evidence identifier. The renderer adds the source citation and keeps the original detailed blocks and limitations. The sole correction after the initial run bound the output schema to the supplied extracts, admitted the longest renderer excerpts and prioritised approved totals for academic fee summaries. The frozen scenarios stayed unchanged.

| Measure | Initial run | Corrected run |
| --- | --- | --- |
| Provider calls | 14 | 17 |
| Returned token usage | 4,186 | 4,629 |
| Validated model responses | 12/18 | 16/18 |
| Responses meeting their independent expected claim and source checks | 7/12 of generated and 7/18 of eligible | 14/16 of generated (87.5%) and 14/18 of eligible (77.8%) |
| Expected exact numeric answers | 1/5 | 5/5 |
| Active official citation checks on generated content | 13/13 | 16/16 |
| Dedicated deterministic checks | 12/12 | 12/12 |
| Median latency for validated model responses | 14.30 s | 13.19 s |
| Peak llama.cpp working set | 1.76 GiB | 1.79 GiB |

The corrected run recorded no output validation rejections and one provider error on the Marathi department question at 26.44 seconds end to end. It returned related excerpts that missed the frozen relevance checks for the canteen and Karvenagar contact questions. The request for counselling hours yielded a deterministic response without the expected evidence. The tested Hindi library question passed. This pilot evaluates comprehension of selected multilingual inputs using English extracts. The validated model text contained no fabricated critical numerical claims or admission guarantees. The dedicated privacy and missing-information cases made no provider calls. The total was 31 inference attempts and zero paid usage. The supplementary backend run passed 77 tests, with the separately executed archive validation covering all 12 opt-in cases.

**Incoming acceptance checkpoint was 44/48 (91.67%).** P3-07 passed with live local inference. P3-24, P3-27, P3-28 and P3-44 remained open at this checkpoint. [Incoming CI run for 9908234](https://github.com/Atharva2007create/MMCOE-Vector/actions/runs/48236584895)

## Final four-criterion remediation

- **Qualification and candidature.** Added a deterministic assessment of declared conditions against the retained 2026–27 CET Cell brochure, including favourable, unfavourable, missing and official-verification-required results. The implementation checks first-year PCM pathways, DSE diploma/B.Sc./D.Voc., postgraduate degree requirements and applicable entrance conditions. It covers Types A–E and All India with explicit examination-location, domicile and parental conditions. It also cites the CET Cell rule for notified eligibility in institutional admissions. Personal condition declarations use yes/no fields and stay outside conversation history and provider input. Remaining gaps include the full non-PCM or alternative first-year pathways, route-specific postgraduate alternative qualification verification and unpublished institute-specific requirements.
- **Scholarship.** Added scoped 2025–26 archived Panjabrao technical-education and Government of India Post-Matric SC guidance. The latter calculates explicitly selected group-based maintenance at archived hosteller or day-scholar rates for up to ten months. The Rajarshi path can calculate a tuition-only estimate using the matching FRA tuition record and archived rate. Examination fee records and approved individual awards remain separate. Applicable current-cycle instructions, complete renewal data and authoritative group assignment remain unverified. [MahaDBT student schemes portal](https://mahadbt2.maharashtra.gov.in/college-student)
- **Documents.** Added 2026–27 CET Cell stages for verification, seat acceptance, original-document institute reporting and confirmation, preserving CAP category proofs. Added distinct institute-level, institutional quota and ACAP guidance under the state rule. The bounded official-source check found MMCOE admission notices and older or undated checklists. A complete year- and programme-specific institutional document schedule remains unverified. The chatbot cites the verified MMCOE address when referral is needed. [MMCOE admission notices](https://mmcoe.edu.in/admission/admission-notice/) · [MMCOE documents page](https://mmcoe.edu.in/admission/document-required/)
- **Generation.** Directed campus-address answers to the archived official postal address and campus canteen location questions to the official facility page. The Marathi department case previously exceeded its 25-second provider timeout, so the local evaluation uses a 40-second upper bound and one call per case. No counselling office hours were verified in the archived MMCOE material. The original eligible scenarios and verdicts remain verbatim, and a separate 20-case answerable set plus three abstention cases was frozen before changes.

| Live measure | Incoming run | Original set rerun | Independent set |
| --- | --- | --- | --- |
| Grounded responses / eligible | 14/18 (77.8%) | 17/18 (94.4%) | 9/20 (45.0%) |
| Expected fact and relevance checks / genuine model responses | 14/16 (87.5%) | 17/17 (100%) | 9/14 (64.3%) |
| Expected numeric answers / numeric scenarios | 5/5 | 5/5 | 2/6 |
| Active official citation checks | 16/16 | 17/17 | 14/14 |
| Separate deterministic and abstention checks | 12/12 | 12/12 | 3/3 |
| Inference calls | 17 | 17 | 14 |
| Median validated-response latency | 13.19 s | 9.32 s | 9.55 s |

The original rerun fixed three failures, covering the canteen, Karvenagar and Marathi department questions. The counselling-hours request still abstained. The independent set returned five validly cited but topically insufficient extracts and fell back or abstained on six eligible requests. Generic diploma and income-rule wording hit the personal-attribute gate. Other cases exposed intent, follow-up or scope gaps for the innovation council, academic fee total, a fee-year follow-up and the cutoff phrasing. The independent run had zero provider errors and zero response-validation rejections. All generated extracts retained active official citations. None supplied a fabricated critical amount or promised admission. Both reruns together made 31 inference calls. Case-level reports are preserved in the ignored `data/reports/phase3-closure-generation-regression.json` and `data/reports/phase3-closure-generation-independent.json` files. The incoming report remains at its original path.

The deterministic regression passed **154/154** with **100/100** held out, including 20 missing-information and 20 security scenarios. Targeted local testing passed **64 tests**, with the session lifecycle test kept in CI. Phase 2 exact structured and future-cycle regressions passed **13/13** and **18/18**. Ruff and formatting checks passed. The original database stayed at `0003_chat`, with matching fingerprints for **246 facts, 19,345 chunks and 19,345 vectors**.

**Final acceptance remains 44/48 (91.67%).** The independent generation thresholds and the three remaining software and source requirements still need work. Phase 3 is partially complete. Phase 4 did not begin.

## Acceptance matrix

| ID | Status | Evidence |
| --- | --- | --- |
| P3-01 | PASS | Verified origin, clean master and 908ca99 at entry. |
| P3-02 | PASS | Baseline Actions run green, 246 facts and 19,345 vectors present under 0002_knowledge. |
| P3-03 | PASS | Phase 2 fingerprints matched before and after the additive migration. |
| P3-04 | PASS | Provider protocol, bounded schema and independent deterministic rendering. |
| P3-05 | PASS | Optional SDK adapter implemented with the intended-audience gate enforced by the application. |
| P3-06 | PASS | Typed limits, server-only SecretStr and default-off model configuration. |
| P3-07 | PASS | Authorised, checksum-verified local Qwen2.5 inference ran through the chatbot. The corrected run produced 16 validated, cited responses. |
| P3-08 | PASS | Live deterministic answers for fees, hostel charges, historical cutoff and official contacts. |
| P3-09 | PASS | Input gates, context, intent, retrieval, answer construction and persistence exercised. |
| P3-10 | PASS | The canonical 47 categories and 15 domains are loaded from coverage.json. |
| P3-11 | PASS | 42/42 main intent assertions and 47/47 separate canonical intent probes. |
| P3-12 | PASS | Combined academic and hostel fees and intake plus placement demonstrated. |
| P3-13 | PASS | Typed academic year, programme, branch, route, quota, rank and percentile extraction tested. |
| P3-14 | PASS | Clarifies ambiguous marks, academic year and cutoff filters without carrying sensitive details forward. |
| P3-15 | PASS | Unsupported actions, unrelated requests and direct prompt injection tested. |
| P3-16 | PASS | Calls the unchanged Phase 2 structured and hybrid knowledge services. |
| P3-17 | PASS | Exact fee, cutoff, intake and deadline routes are separate from explanatory documents. |
| P3-18 | PASS | Verified exact records demonstrated on live PostgreSQL. |
| P3-19 | PASS | Live library and admission-source retrieval exercised. |
| P3-20 | PASS | Comparable programme records and distinct fee components use separate citations. |
| P3-21 | PASS | Both library regressions resolved. Supplemental tests verify direct versus related evidence and unknown capacity, hours and live availability. |
| P3-22 | PASS | Unauthorised live requests, explicit missing years and contradictory verified facts handled separately from outages. |
| P3-23 | PASS | Live DSE and JEE percentile examples and deterministic rank direction tested. |
| P3-24 | FAIL | Compound checks now cover documented PCM, DSE, postgraduate and candidature pathways. Alternative first-year and route-specific postgraduate checks remain incomplete. |
| P3-25 | PASS | Live two-branch intake and placement retrieval at a shared academic year, with missing metrics left explicit. |
| P3-26 | PASS | Fixed-precision fee totals preserve components and deposits, and exclude unknown charges. |
| P3-27 | FAIL | Three archived schemes now support scoped advice or calculations. Current cycle, verified examination fees, group assignment and complete renewal coverage remain incomplete. |
| P3-28 | FAIL | 2026–27 verification, allotment, reporting, confirmation and institute-level guidance are available. Programme-specific institutional and ACAP originals still need a verified MMCOE checklist. |
| P3-29 | PASS | Versioned backend instructions restrict evidence selection and arbitrary operations. |
| P3-30 | PASS | Bounded evidence payload and retrieval calls. No full conversations are sent. |
| P3-31 | PASS | Validated schema accepts only retrieved evidence identifiers, with bounded fallback. |
| P3-32 | PASS | Citations come from active, scoped official metadata and retain page or section when published. |
| P3-33 | PASS | Free-form provider claims and unknown identifiers cannot enter the rendering path. |
| P3-34 | PASS | Deterministic formatting and malformed response fallback verified. |
| P3-35 | PASS | Owner-token hashing, PostgreSQL sessions, expiry, clearing and deletion tested. |
| P3-36 | PASS | Branch and year corrections tested, including live fee follow-up. |
| P3-37 | PASS | Versioned typed create, send, history, clear, delete and status operations. |
| P3-38 | PASS | Typed answers, statuses, citations, structured blocks and clarification fields. |
| P3-39 | PASS | Unicode, Devanagari extraction and multilingual inputs exercised. Deterministic text is English. |
| P3-40 | PASS | Direct user and indirect document instruction tests passed. |
| P3-41 | PASS | Token isolation, expiry, body size checks, rate limits and history minimisation tested. |
| P3-42 | PASS | Bounded provider retries, per-peer rate limits, concurrency and redacted structured logs. |
| P3-43 | PASS | 154 cases across seven groups plus 47 canonical intent probes. |
| P3-44 | FAIL | The original rerun reached 17/18. Independent checks reached 9/14 generated responses and 9/20 eligible cases, below both 90% targets. Independent citations passed 14/14 and expected numeric scenarios passed 2/6. |
| P3-45 | PASS | Exact arithmetic, missing information, privacy, conflict and isolation covered by tests and live checks. |
| P3-46 | PASS | Local and matching GitHub CI passed at the verified starting commit. Remediation verification is tracked separately. |
| P3-47 | PASS | This report records provider, API, checks, remaining gaps and Phase 4 handover. |
| P3-48 | PASS | Starting implementation is synchronised and CI passed. Remediation commit synchronisation and CI must be verified separately. Phase 4 has not begun. |

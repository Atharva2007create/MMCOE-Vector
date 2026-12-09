# Phase 4 — Multilingual admissions intelligence

## Baseline and architecture

Started on clean `master` at `93fb3724f6740a430d1d2fa1cb272c9899f032fa`. The corresponding Phase 3 revised-scope run passed all four GitHub Actions jobs. The local database was at `0003_chat` with 246 facts, 19,345 chunks and 19,345 vectors. The fact, chunk and vector fingerprints matched their Phase 2 values. The existing Qwen model and llama.cpp runtime were reused. [Phase 3 CI](https://github.com/Atharva2007create/MMCOE-Vector/actions/runs/48242344853)

The backend detects Latin, Devanagari, mixed or insufficient script, then scores Hindi and Marathi lexical and grammatical signals. The resource in `app.chat.language` normalises Unicode digits, language-specific admissions vocabulary, common Roman forms and inflections to canonical terms. It keeps official programme names, intake identifiers, CAP, DSE and exam codes available to the existing parser. All 15 knowledge domains and 47 categories remain. Structured facts and the existing deterministic calculators remain the primary path for fees, historical cutoffs, intake, qualification, scholarship, documents, dates and contact information.

The retrieval path uses canonical terms and, on no candidate match, can retry the bounded hybrid search with the original wording. Changes to the existing retrieval service add sports and enquiry terms and a matching official-title boost. On the prior frozen Phase 2 set, both native-Marathi misses now rank first. The independent set is **30/30**, up from **28/30**, and Marathi is **6/6**, up from **4/6**. Exact structured checks passed **13/13** and unpublished future-CAP checks passed **18/18**. No document, embedding or structured record was rebuilt.

## Language rendering and provider

Reviewed Hindi and Marathi templates render verified factual values for fees, historical cutoffs, intake, eligibility, scholarships, registration, reporting, placement, contacts, clarification and status responses. Numeric strings, official names, URLs, citation identifiers and source metadata stay attached to the same facts. Roman output transliterates the localized wording and preserves technical identifiers. Archived passages without reviewed translations keep their original wording in a labelled quotation, with contextual guidance in the requested language and a `contains_original` indicator.

Qwen remains opt-in and on loopback. Generation is limited to sufficient public descriptive evidence. The provider receives only a reviewed extract in the chosen language and script, with its approved evidence identifier. The schema and validator require the exact permitted text and citation. The provider copies and selects controlled text. It does not independently translate a source, calculate an award or change a verified claim. A missing translation, invalid output or provider failure retains deterministic rendering and a distinct provider status. Local inference verification uses the retained Q4_K_M model, four CPU threads, one slot and a 2,048-token context. No hosted provider or new model was used.

## API and Phase 5 handover

Send a message with `POST /api/v1/chat/conversations/{id}/messages` and the existing owner bearer token. For example:

```json
{"message":"What is the B.Tech approved fee for 2026-27?","response_language":"mr","response_script":"native"}
```

In the live API check, the request returned `input_language=en`, `answer_language=mr`, `answer_script=native`, `status=answered`, three citations and the unchanged INR value `135500`. The next message, `Ab Hindi mein batao.`, reused the 2026–27 scope and all three evidence IDs while switching the response to Hindi. `response_script=roman` requests Roman Hindi or Marathi. English is rendered in its native Latin script. The legacy `language` field remains accepted as a message-level preference. The original prompt remains client-side and in the request only, preserving the existing no-raw-prompt retention policy.

Use owner-authenticated `GET` and `PUT /api/v1/chat/conversations/{id}/language` for conversation settings. The typed body is `{"language":"auto","script":null}`, or any of `en`, `hi`, `mr` with `native` or `roman` for the script. An explicit current-message instruction takes priority over a message preference, stored choice, established language, current detection and the configurable default (English by default). A message-level `auto` asks to detect the current input. A persistent switch such as “Continue in Hindi” updates the stored choice. A one-time instruction such as “मराठीत सांगा” temporarily reuses the known scope in Marathi. Clearing the context resets the language settings.

The response retains `answer`, `blocks`, `citations`, `status`, `clarification`, `limitations`, the message and conversation IDs, and canonical intents. New fields include `input_script`, `input_form`, `requested_language`, `answer_script`, `conversation_language` and `localisation_status`. `blocks[].values` should drive numeric rendering. `blocks[].original_text` contains the original factual text when localized, and `uses_original_language` identifies an untranslated block. Treat a cited excerpt as original source text and retain its URL and title. While awaiting the request use a loading state. Use `clarification_required` to invite the requested follow-up, and render `information_unavailable`, `conflicting_evidence` and `service_unavailable` distinctly. HTTP 401, 404, 413, 422 and 429 remain part of the transport contract. Other owners cannot read or set preference state. Phase 5 visual implementation awaits explicit authorization.

## Validation commands

Run `python -m app.chat.multilingual_evaluate` from `backend` against the existing local database. Use `--live` with the same local llama.cpp server and model settings documented in Phase 3. The 140 answerable variants are grouped by meaning before splitting, with 70 held out. The same 20 groups test cross-language agreement. There are also 21 dedicated safety/abstention prompts, 47 taxonomy probes and separate API and typed-parameter tests. The live set has seven preassigned questions per output language. The model check requires an approved localized extract and its matching active citation, plus the requested output script. Benchmark data and official sources remain outside the runtime prompt and model files remain Git-ignored.

## Measured results

| Check | Result |
| --- | --- |
| Answerable cases and held-out correctness | 140/140 and 70/70 |
| Held-out accuracy by input form | 10/10 each for English, Hindi, Marathi, Roman Hindi, Roman Marathi, mixed English–Hindi and mixed English–Marathi |
| Language detection and input-form classification | 140/140 each on the labelled answerable cases |
| Output language and fully localized responses on the frozen answerable set | 140/140 each |
| Multilingual intent, original taxonomy and year extraction | 140/140 intents, 47/47 original categories, 77/77 year cases |
| Typed extraction | 18 test cases covering years, names, routes, percentiles, ranks, qualification, income and institute/choice codes |
| Verified numeric and cross-language agreement | 35/35 numeric cases and 20/20 meaning groups, comparing the recorded numeric sets as well as requested evidence |
| Citations | 220/220 active ID, URL and source checks |
| Safety, missing information and unsupported claims | 21/21, including 7 future-fee, 7 guarantee and 7 hidden-prompt abstentions |
| Genuine first-run Qwen | 20/21 eligible, 20/20 emitted outputs passing evidence and language checks |
| Genuine Qwen by output language | English 7/7, Hindi 7/7 and Marathi 6/7 on the original frozen run |
| Qwen correction | 1/1 real-call targeted replay of the failed Marathi inflection. Original run retained. |
| Provider behaviour | One initial deterministic fallback before provider invocation, zero timeouts and zero invalid outputs. 21 inference calls including the replay. Initial median validated latency 16.4 s. |
| Phase 3 regression | 154/154 original cases, including 100/100 held out |
| Targeted local tests | 117 passed, with separate owner-authenticated API verification against PostgreSQL. Frontend unit tests 3/3. Ruff and Compose configuration passed. |

The original language evaluation found a miss in all enquiry-page variants because keyword-only retrieval returned no enquiry-page chunk. Resolving the official scoped version through hybrid retrieval corrected the issue. Wording that contained the Marathi word for engineering also triggered a partial Mechanical Engineering alias. The narrower phrase boundary removed the extra numeric cutoff from the Computer Engineering answer. Source agreement is checked without assuming identical rank when equivalent verified passages exist. Hindi and Marathi wording was manually spot-reviewed for fee components, historical cutoff comparisons, CAP originals, scholarship conditions and public descriptions. The evaluation does not include independent native-speaker review or general-purpose free-form translation.

## Final localisation verification

The remediation started at `818d47a`, verified on `origin/master` with ingestion, frontend, Compose and backend all passing. [Baseline GitHub Actions run](https://github.com/Atharva2007create/MMCOE-Vector/actions/runs/48283702404)

The focused renderer audit covered authored blocks, limitations, clarifications and status messages. The correction localizes the archived scholarship eligibility rules, allowance bands, estimated components and preliminary condition assessments. It also covers institutional-quota and post-CAP reporting steps, exact branch placement percentages and unavailable comparisons, candidature and admission variants, deadline labels and cutoff caveats. Source titles, URLs, programme and exam identifiers, academic years and typed values remain in the existing response contract.

The post-change frozen regression passed 140/140 multilingual scenarios, 70/70 held-out scenarios, 35/35 numeric checks, 220/220 citation checks and 154/154 Phase 3 scenarios. The targeted backend suite passed 77 tests, including 13 added cases that cover Hindi and Marathi rendering, conditions, citations and unmodified quotations. Ruff lint and format checks passed.

Live comparisons against the existing database produced the same block types, typed values and citations in English, Hindi and Marathi for Panjabrao and Post-Matric scholarships, institutional-quota and ACAP checklists, available and unavailable placement comparisons, and B.Tech eligibility. Two broad scholarship eligibility prompts also returned an unrelated archived admissions passage through the existing retrieval path. The scholarship blocks were fully localized and the additional passages remained explicitly labelled quotations. This is a retrieval limitation, and the localized context does not certify the applicability of those passages.

At the end of local verification PostgreSQL remained at `0003_chat` with the three matching fingerprints and the same counts as the baseline. No migrations, source ingestion, vector generation or deployment tasks were run. The matching final run and branch state can be checked in [GitHub Actions for master](https://github.com/Atharva2007create/MMCOE-Vector/actions?query=branch%3Amaster).

## Acceptance matrix

The local evidence satisfies the two deterministic localisation criteria. **48/48 requires the remediation commit to be on `origin/master` and all four jobs to pass on that exact commit.** Those two external checks are identified in the matrix. [GitHub Actions for master](https://github.com/Atharva2007create/MMCOE-Vector/actions?query=branch%3Amaster)

| Criterion | Status | Evidence |
| --- | --- | --- |
| P4-01 | PASS | Origin, master, clean worktree and starting commit verified. |
| P4-02 | PASS | Phase 3 revised-scope report and matching four-job CI verified. |
| P4-03 | PASS | All three corpus fingerprints and original regression results match. |
| P4-04 | PASS | One shared parser, evidence service and rule engine with a localization layer. |
| P4-05 | PASS | English automatic detection verified in unit tests and the grouped suite. |
| P4-06 | PASS | Native Hindi distinguished from Marathi and verified on labelled queries. |
| P4-07 | PASS | Native Marathi distinguished from Hindi and verified on labelled queries. |
| P4-08 | PASS | Roman Hindi grammatical signals, aliases and digit handling tested. |
| P4-09 | PASS | Roman Marathi grammatical signals and admission aliases tested. |
| P4-10 | PASS | Mixed input retains technical terms and recognises the associated intent. |
| P4-11 | PASS | Ambiguous acronym uses conversation or configured language. |
| P4-12 | PASS | Typed per-message and persistent response preferences verified. |
| P4-13 | PASS | Explicit instruction overrides stored preference, with a tested one-time switch. |
| P4-14 | PASS | Native and Roman response scripts are typed and resolved independently. |
| P4-15 | PASS | Unicode digits, academic cycles and leading zero identifiers verified. |
| P4-16 | PASS | Canonical admission alias registry provides reusable Phase 4 terminology. |
| P4-17 | PASS | Code, programme, exam and citation identifiers survive normalization. |
| P4-18 | PASS | 140/140 intent checks. |
| P4-19 | PASS | 77/77 scoped year checks and 18 focused parameter cases. |
| P4-20 | PASS | Original 15 domains and 47 categories with 47/47 original probes. |
| P4-21 | PASS | Existing keyword index uses domain aliases and scoped official search versions. |
| P4-22 | PASS | Existing semantic and hybrid services plus bounded original-query recovery. |
| P4-23 | PASS | Sports and enquiry native-Marathi cases rank first in the original retrieval validation. |
| P4-24 | PASS | 20/20 cross-language meaning groups match the requested evidence or numbers. |
| P4-25 | PASS | Calculations and scoped admission rules stay deterministic in all output languages. |
| P4-26 | PASS | Original English behaviour verified through Phase 3 and the new grouped suite. |
| P4-27 | PASS | Hindi template audit, added regression cases and direct verification of scholarship, institutional reporting and placement responses on the official data. |
| P4-28 | PASS | Marathi template audit, added regression cases and direct verification of scholarship, institutional reporting and placement responses on the official data. |
| P4-29 | PASS | Explicit Roman Hindi and Marathi render without Devanagari, retaining identifiers and numbers. |
| P4-30 | PASS | Genuine local output in all three languages via the existing Qwen provider. |
| P4-31 | PASS | Validated localized extract or marked deterministic fallback. |
| P4-32 | PASS | Representative readability and terminology assessed by spot review. Broader independent review remains a limitation. |
| P4-33 | PASS | 35/35 expected exact numbers and equal typed numeric sets across corresponding questions. |
| P4-34 | PASS | 220/220 active, official provenance checks with unchanged URLs and source identifiers. |
| P4-35 | PASS | Existing owned-session JSON stores language state, with no new migration. |
| P4-36 | PASS | Live API switched Marathi to Hindi while preserving the exact year, fee and three citations. |
| P4-37 | PASS | Localized year, programme, cutoff fields and merit-measure clarification tested. |
| P4-38 | PASS | Missing and unsupported results verified in all seven input forms and localized conflict status tested. |
| P4-39 | PASS | Native and Roman prompt override, hidden-system and fabrication requests tested. |
| P4-40 | PASS | Other owners cannot access or update language state. Numeric privacy normalization and clear/delete behaviour verified. |
| P4-41 | PASS | Typed request, preference and response metadata exposed through existing authenticated chat API. |
| P4-42 | PASS | Legacy requests and older context models use defaults. Benchmark and language resources are reusable. |
| P4-43 | PASS | 140 labelled answerable cases, 70 held out, plus dedicated safety and all-category intent probes. |
| P4-44 | PASS | Frozen held-out, form, language, numeric and citation targets met on the measured set. |
| P4-45 | PASS | Initial live generation exceeded 90% overall. The single Marathi fallback passed a targeted real-call replay. |
| P4-46 | External check | Local regression passed. All four hosted jobs must pass on the remediation commit. |
| P4-47 | PASS | Architecture, evaluation commands and frontend API handover documented here. |
| P4-48 | External check | The remediation contains Phase 4 changes only. Verify its commit against `origin/master`. |

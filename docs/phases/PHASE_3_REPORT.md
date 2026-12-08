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

## Acceptance matrix

| ID | Status | Evidence |
| --- | --- | --- |
| P3-01 | PASS | Verified origin, clean master and 908ca99 at entry. |
| P3-02 | PASS | Baseline Actions run green, 246 facts and 19,345 vectors present under 0002_knowledge. |
| P3-03 | PASS | Phase 2 fingerprints matched before and after the additive migration. |
| P3-04 | PASS | Provider protocol, bounded schema and independent deterministic rendering. |
| P3-05 | PASS | Optional SDK adapter implemented with the intended-audience gate enforced by the application. |
| P3-06 | PASS | Typed limits, server-only SecretStr and default-off model configuration. |
| P3-07 | BLOCKED | Gemini terms conflict with the intended audience. No local generation server was available. |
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
| P3-21 | FAIL | Exact records enforce scope and authority. General document sufficiency still needs broader validation. |
| P3-22 | PASS | Unauthorised live requests, explicit missing years and contradictory verified facts handled separately from outages. |
| P3-23 | PASS | Live DSE and JEE percentile examples and deterministic rank direction tested. |
| P3-24 | FAIL | Historical advisory comparison works. Complete qualification and candidature assessment remains incomplete. |
| P3-25 | PASS | Live two-branch intake and placement retrieval at a shared academic year, with missing metrics left explicit. |
| P3-26 | PASS | Fixed-precision fee totals preserve components and deposits, and exclude unknown charges. |
| P3-27 | FAIL | Official scholarship evidence and caveats available. Current scheme-specific eligibility and benefit arithmetic remain incomplete. |
| P3-28 | FAIL | Cited procedure excerpts and checklist blocks exist. A complete route-conditional checklist has not been verified. |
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
| P3-44 | BLOCKED | Zero real generation calls. Held-out live-generation claim quality remains unmeasured. |
| P3-45 | PASS | Exact arithmetic, missing information, privacy, conflict and isolation covered by tests and live checks. |
| P3-46 | BLOCKED | Local regression passed. Final matching GitHub CI must be verified separately. |
| P3-47 | PASS | This report records provider, API, checks, remaining gaps and Phase 4 handover. |
| P3-48 | BLOCKED | The final push and matching CI must be verified separately. Phase 4 has not begun. |

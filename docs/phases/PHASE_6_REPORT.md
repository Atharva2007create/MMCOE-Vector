# Phase 6 — Frontend–backend integration and system stability

The working baseline was `master` at `66d31bfaf704d746b4f20994cfc2db9d4ae25fd4`. Local and remote commits matched, the Phase 5 report recorded 48 accepted criteria, and all four jobs in [Phase 5 CI](https://github.com/Atharva2007create/MMCOE-Vector/actions/runs/48744000195) passed.

**Phase 6 complete within the approved scope. All 48 acceptance criteria passed.** The integrated system is ready for the separately authorised Phase 7 evaluation.

## Running system and API

The browser at `http://127.0.0.1:3000` uses the existing typed client and FastAPI under `/api/v1/chat`. Compose uses the loopback-published backend port and connects to PostgreSQL on the internal network. Browser CORS uses explicit loopback origins with `PUT` for language settings and exposes `Retry-After`. The Next.js development server also allows the IPv4 loopback hostname for its dev-only assets and endpoints. For alternate ports, align `NEXT_PUBLIC_API_BASE_URL`, `CORS_ALLOWED_ORIGINS`, `FRONTEND_PORT` and `BACKEND_PORT`. Backend readiness checks the database migration and chat tables. The client reports degraded or unavailable services and exposes recovery actions using real HTTP and application errors.

The browser stores the opaque anonymous session credentials and expiry in session storage. An owned session supports message submission, bounded assistant-only history, context clear, language GET and PUT, and deletion. On refresh the client distinguishes saved assistant replies from the transient transcript. Home and Resume keep the active session. New Chat starts a separate conversation and discards pending UI updates. Authorised deletion removes the conversation and its dependent chat metadata. Failed ownership and expired sessions recover through a fresh anonymous session. UI locale is independent of reply language. Reply mode and native or Roman script are captured per turn and restored through the owned settings endpoint.

The existing structured answer blocks carry fee components, amounts, route and year, cutoff dimensions and measure, placement values, reporting requirements and conditional scholarship examples. Amounts and measure values use the backend evidence representation. Uncertain inputs and missing facts receive clarification, conditional explanations or explicit unavailability. Source IDs associate blocks with official titles, URLs, record metadata and publication date when supplied. The browser validates external links and opens valid links with `noopener noreferrer`. Attachments remain disabled. Stop cancels local waiting and suppresses stale results.

## Request and storage guarantees

For keyed submissions the browser sends a UUID and reuses it after an uncertain response. The backend locks the owned conversation row before checking or recording the request. `0004_chat_requests` adds a conversation-scoped request ledger with a keyed payload digest and the ID of an eligible bounded assistant reply. It stores no raw question or duplicate answer. Replay returns the same accessible reply, conflicting reuse returns HTTP 409, and intentionally unretained or cleared replies return HTTP 410. Transient application unavailability stays retryable. The guarantee covers committed effects within the owned live conversation. Work that rolled back can execute again. Conversation deletion and expiry cascade to the ledger. Older unkeyed clients retain the existing contract.

The current Docker Compose command applies Alembic head at backend startup. The migration is additive and was verified at `0004_chat_requests` against the existing database. Schedule any rollback to `0003_chat` with a matching application rollback because removing the ledger drops request replay metadata. The database volume and embedding assets can be reused across backend redeployments.

## Backend image and local verification

The previous backend container lacked NumPy and returned `service_unavailable` for archive searches that required local query encoding. A rebuild then reported that it could not resolve `psycopg-binary==3.3.9`. Both the old and replacement Psycopg wheels are published for CPython 3.14 and Linux x86-64 on public PyPI. The index response used by the failed build was unavailable for inspection. The shared lock now pins both Psycopg packages to `3.3.10`. The Docker build defaults to public PyPI and checks dependency consistency and imports. NumPy, ONNX Runtime and Tokenizers retain their existing pins. The E5 model and its cache remain the same. This step concerns query-time encoding and reuses the stored vectors. [Psycopg 3.3.10](https://pypi.org/project/psycopg/3.3.10/) · [Linux wheel metadata](https://pypi.org/project/psycopg-binary/3.3.10/#files).

```powershell
docker compose config --quiet
docker compose up -d --no-deps --build --wait backend
docker compose exec -T backend python -m pip check
docker compose exec -T backend python -c "from app.knowledge.embeddings import LocalEncoder; print(len(LocalEncoder().encode(['campus'], 'query')[0]))"
docker compose exec -T backend alembic current
curl.exe -fsS http://127.0.0.1:8000/ready
```

The rebuilt backend printed `384` in the Docker encoder probe. Existing E5 files must be available in `data/processed/model-cache`. Existing Compose defaults target deterministic chat generation. The separate native Qwen verification started and stopped the existing pinned local runtime and used the live database.

Run the browser coverage and lifecycle checks serially to respect the default localhost chat rate limit. A Chrome installation is required for these checks. `PHASE6_EVIDENCE` can point to an untracked directory for JSON results and welcome screenshots. The API probe deliberately waits for rate-window capacity.

```powershell
$env:SMOKE_FRONTEND_URL = 'http://127.0.0.1:3000'
node frontend/tests/phase6-live-browser.mjs
$env:PHASE6_PROBES = 'lifecycle'
node frontend/tests/phase6-live-browser.mjs
Remove-Item Env:PHASE6_PROBES
node frontend/tests/phase6-live-api.mjs
```

## Verified regressions and database integrity

| Check | Result |
| --- | --- |
| Phase 2 frozen retrieval and structured evidence | 30/30 and 13/13 |
| Phase 3 frozen backend regression | 154/154 |
| Phase 4 multilingual, held-out, numerical and citation checks | 140/140, 70/70, 35/35 and 220/220 |
| Phase 4 answer consistency, safety and taxonomy | 20/20, 21/21 and 47/47 |
| Backend local tests | 130 passed, 24 disposable-database tests deselected |
| Frontend lint, format, TypeScript, unit tests and production build | Passed, including 10/10 unit tests |
| Frontend browser fixtures | 19 groups passed, including landscape, 200% reflow, keyboard, timeout, malformed payload handling and safe text rendering |
| Pinned local Qwen on nine live requests | 9/9 evidence-validated responses, three per language, 12.93 seconds median, zero fallbacks |

The rebuilt local stack served the approved welcome and live API at the required IPv4 address. All eight viewport configurations fit the composer without horizontal document overflow. The 1366 × 768 welcome capture matched the baseline pixel for pixel. At 390 × 844, the only changed region was the development indicator area in the bottom-left corner. These were Chrome viewport checks.

The 60-question browser sweep measured 3.31 seconds to welcome and API readiness, 561 ms median for guided prompts, 700 ms for the admissions set and 694 ms for the multilingual set. Browser request timings include rendering and exclude pacing between questions. The cold first retrieval took 6.94 seconds and one contact request took 7.10 seconds. A warm archive address response took 414 ms. The lost-response retry restored the accepted reply in 280 ms. The local generation measurement is separate from these deterministic browser paths.

Initial browser coverage found the CAP routing gap and a clarification reply that was classified as general DSE guidance. Routing now recognizes explicit CAP application questions and retains cutoff intent when the user supplies the missing round and category in a DSE clarification reply. The separate general DSE eligibility intent still applies to eligibility questions. A test expectation for the archived cutoff also required a fully answered status even though the real response correctly provides both the exact cited cutoff and source limitations. The rerun checks the numeric value and citation with either evidence-backed status.

### Integration coverage

All 20 guided prompts were submitted through the real browser API. The five portal controls opened the expected authority URLs in the link confirmation. The 19 live admissions scenarios covered institution, programmes, branch, admissions, eligibility, CAP, archived cutoff, fee, hostel, scholarship, net fee, reporting documents, second year, postgraduate, comparison, contact, future year, vacancies and partial records. The conflict presentation was verified in a controlled browser contract fixture. The supplemental live scholarship example returned the cited conditional amount ₹1,213.00 and included the applicable limitations. The general net-fee query returned verified unavailability.

The 21 browser language scenarios cover English and native, Roman and mixed Hindi and Marathi for the approved B.Tech fee, archived DSE cutoff and official postal address. The run checks the returned input form and output language, exact numeric amounts or official address citation, and the rendered card. API and fixture checks supplement these runs with direct ownership, input limits, timeout, malformed-response recovery, safe markup and session expiry coverage.

The lifecycle coverage spans anonymous creation, first turn, retained follow-up context, ambiguity and clarification, clarification reply, branch and year switches, Home and Resume, New Chat confirmation and cancellation, fresh-session isolation, partial refresh, expiry, owned deletion, cross-session history and cross-session delete. The final live browser run confirms the user-facing flow. New Chat pending-response rejection and expiry UI were exercised using controlled fixtures. Ownership and inaccessible history were verified against the live API.

GitHub `master` was verified at `9621982ba9b6bb25945455e16d3eb21fabeb39d6`. Ingestion, Backend, Frontend and Compose passed for that implementation checkpoint. The Compose job used the required IPv4 browser address. [Implementation CI run](https://github.com/Atharva2007create/MMCOE-Vector/actions/runs/48762654246).

GitHub `master` was subsequently verified at `0251c11edf0fc1f7d0c4a0f07215e7c7ebe9440a`, with a clean source checkout. Ingestion, Backend, Frontend and Compose all passed again, including the real HTTP, PostgreSQL, pgvector and IPv4 browser checks. [Final implementation CI run](https://github.com/Atharva2007create/MMCOE-Vector/actions/runs/48764552648).

| Knowledge table | Rows | Identical before and after migration |
| --- | ---: | --- |
| `kb_fact` | 246 | `9722d5e3e9a74e0698e44a1ec99f5f37` |
| `kb_chunk` | 19,345 | `4ed40e79b12c8014ed08d71c57e5d806` |
| `kb_embedding` | 19,345 | `9309cede36aff424fab789130b71c61d` |

## Acceptance matrix

48/48 passed. The Phase 6 boundary was observed throughout verification.

| ID | Requirement | Status | Evidence and remaining verification |
| --- | --- | --- | --- |
| P6-01 | Repository, branch, baseline and Phase 5 closure | PASS | Matching Phase 5 SHA and four successful baseline jobs. |
| P6-02 | Existing Phase 0–5 functionality | PASS | Frozen retrieval, deterministic and multilingual suites, and Phase 5 browser fixtures. |
| P6-03 | Phase 5 visual identity | PASS | Artwork, stylesheet and shell preserved. Initial desktop capture matched pixel for pixel and mobile difference was confined to the development indicator area. |
| P6-04 | Docker, database and inference | PASS | Rebuilt Docker encoder returned 384 dimensions, database ready, and native Qwen verified. |
| P6-05 | Actual browser-to-backend connectivity | PASS | Browser reached real chat status and admission answers. |
| P6-06 | Local and Docker configuration | PASS | Compose validation, both rebuilds, host API checks and the IPv4 browser smoke job passed. |
| P6-07 | CORS or same-origin integration | PASS | Actual IPv4 loopback `PUT` preflight and CORS regression test passed. |
| P6-08 | Typed API operations | PASS | Client includes status, create, send, history, clear, preference GET and PUT, and deletion. TypeScript passed. |
| P6-09 | Service availability and degradation | PASS | Browser fixture and actual Docker application-unavailable response during runtime diagnosis. |
| P6-10 | HTTP and application errors | PASS | Fixture error handling and live 409, 410, 404 and 401 checks. |
| P6-11 | Anonymous session creation and ownership | PASS | Live synthetic sessions and owner checks. |
| P6-12 | Live submission and rendering | PASS | Actual browser responses and structured answer cards observed. |
| P6-13 | Follow-up context | PASS | Live hostel follow-up retained the context year and returned typed fees. |
| P6-14 | Clarification and reply | PASS | The live browser asked for cutoff details and then returned the cited historical value from the user's clarification reply. |
| P6-15 | Home and Resume | PASS | Live Home and Resume retained all four turns. |
| P6-16 | New Chat isolation | PASS | Browser isolation and stale-result fixtures plus live separate-session request verification. |
| P6-17 | Privacy-safe refresh and partial history | PASS | Live refresh restored owned assistant-only history and no user bubbles. |
| P6-18 | Expiry and inaccessible session recovery | PASS | Existing expiry protection and browser known-expiry fixture. Live cross-owner history denied. |
| P6-19 | Authorised deletion | PASS | Live owned deletion and inaccessible history verified. |
| P6-20 | Cross-session access and deletion protection | PASS | Live owner mismatch returned 404 for history and delete. |
| P6-21 | Persistent browser language settings | PASS | Live PUT saved Marathi, owned GET restored it on refresh, and the English input received a Marathi answer. |
| P6-22 | Auto reply-language detection | PASS | The live browser detected and used each expected language in Auto mode. |
| P6-23 | Seven live input forms | PASS | Twenty-one real browser submissions covered English and native, Roman and mixed Hindi and Marathi. |
| P6-24 | English, Hindi and Marathi rendering | PASS | All three languages rendered real fee, cutoff and address answers. |
| P6-25 | Native/Roman script and precedence | PASS | Browser fixtures and real saved Roman Marathi output on an English input. |
| P6-26 | Pending language changes and cross-language context | PASS | Frozen multilingual continuity checks and pending locale isolation fixture. |
| P6-27 | Live fee breakdown | PASS | Live fee response and fee card observed. Phase 2 verified exact amounts and years. |
| P6-28 | Live cutoff | PASS | Real browser returned and rendered the typed historical cutoff with its citation and source limitations. |
| P6-29 | Scholarship and conditional net fees | PASS | Live scholarship rules, a cited ₹1,213.00 conditional reimbursement example and honest net-fee unavailability. |
| P6-30 | Eligibility and documents | PASS | Real eligibility and reporting-document scenarios rendered the available conditions and limitations. |
| P6-31 | Comparison, roadmap and unavailability | PASS | Live branch comparison, admission process, partial placement data, future-year and vacancy unavailability. |
| P6-32 | Citation association | PASS | Frozen citation validation, typed claim references and answer-card sources. |
| P6-33 | Source destinations and link safety | PASS | Five real browser portal destinations and unsafe-link fixture coverage. |
| P6-34 | Exact numbers, partial information and conflicts | PASS | Numeric and structured suites. Conflict rendering exercised with controlled fixtures. |
| P6-35 | Deduplication | PASS | Concurrent live API submissions returned one persisted reply and the same response ID. |
| P6-36 | Retry and uncertain completion | PASS | A deliberately dropped real response recovered with the same UUID, response ID and single rendered bubble. |
| P6-37 | Local Stop and stale rejection | PASS | Browser fixtures exercised Stop and stale responses on confirmed New Chat. |
| P6-38 | Rate limit, timeout and network recovery | PASS | Browser recovery fixtures and CORS support for `Retry-After`. |
| P6-39 | Input, Unicode limits and malformed input | PASS | Live request checks confirmed allowed 1,500 characters, rejected overflow, byte bound and malformed JSON. |
| P6-40 | Moderation, scope and prompt injection | PASS | Frozen safety and taxonomy suites with existing safety boundaries. |
| P6-41 | Privacy, ownership, safe rendering and secrets | PASS | Live wrong-owner, no-token and non-replayable private-input probes, with client and repository checks. |
| P6-42 | Disabled optional capabilities | PASS | Disabled attachment control and local-only Stop. Chat has no streaming endpoint. |
| P6-43 | Live admissions and guided navigation coverage | PASS | 20 guided and 19 admissions scenarios exercised live, with controlled conflicting-evidence presentation and an extra live conditional example. |
| P6-44 | Live multilingual and actual inference coverage | PASS | 21 live browser queries across seven input forms, plus 9/9 validated native Qwen generations. |
| P6-45 | Responsiveness, accessibility and visual regression | PASS | Eight live viewport widths, desktop and mobile comparison, browser fixture keyboard and reflow. Real assistive technology evaluation remains for Phase 7. |
| P6-46 | Existing frontend and backend regressions | PASS | Local backend and frontend suites plus frozen Phase 2–4 regressions. |
| P6-47 | Fingerprints and documentation | PASS | Three before/after fingerprints and this report. |
| P6-48 | GitHub sync, CI and phase boundary | PASS | The final implementation SHA matched `origin/master`, all four jobs passed in run `48764552648`, and the work stopped at Phase 6. |

## Handover for Phase 7

Carry forward the deferred working-professional fees, historical route-specific coverage and final 2027–28 CAP and fee releases. Evaluate scholarship evidence relevance independently from verified eligibility and benefit arithmetic. Keep the remaining native Marathi retrieval misses, moderation classification edge cases, and local-generation fallback behaviour explicit. The native provider measurements represent a small local sample. Broader evaluation should cover all query domains, language forms, factual and numerical accuracy, citation traceability, uncertainty, misuse, performance, real devices and assistive technologies. Institutional asset approval and production privacy wording still need institutional review. Attachments, streaming and backend cancellation require their own scope and verification.

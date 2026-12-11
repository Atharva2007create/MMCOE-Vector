# Phase 5 — MMCOE Vector frontend

## Baseline and scope

Development started from a clean `master` at `6798e37b2f6b1baef5c207ecbb685dc6a3c3d40c`. The configured `origin` is `Atharva2007create/MMCOE-Vector`, and its master matched the baseline. Phase 4 had passed all four jobs on that commit. Phase 5 changes are limited to the frontend, its tests, and this handover. [Phase 4 baseline CI](https://github.com/Atharva2007create/MMCOE-Vector/actions/runs/48287477648)

The supplied V2.0 presentation provides the visual and interaction reference. The original cover provides the institutional identity, and slides 84–90 govern the inconsistent illustrations. The frontend uses one responsive Next.js and React shell, one typed FastAPI client and one shared English, Hindi and Marathi dictionary. The six welcome cards are About MMCOE, Courses & Branches, Admission Process, Fees & Scholarships, Important Links, and Ask Anything. The first four open five questions each. Links opens a separate five-portal list, and Ask Anything focuses the existing composer. All locales share the same topic and question IDs. The official portal list follows the five existing registry entries. Citation links also use the source-specific collection paths.

## Institutional assets and visual system

| Development asset | Provenance and use |
| --- | --- |
| Logo | Slide 8 desktop mockup, `ppt/media/image3.jpg`. Cropped to the logo’s approved white rounded treatment. |
| Campus artwork and graduation-cap robot | Slide 8 desktop and mobile mockups, `image3.jpg` and `image4.jpg`. A separate art-only crop for each viewport retains the blend between the supplied robot and campus photo. Welcome text and controls are real HTML outside the crop. |
| Cap divider | Slide 8 desktop image, cropped to the cap. The horizontal rules use the shared red token. |
| Footer and Marathi motto | Matching desktop and mobile crops from slide 8. These retain the original skyline and motto. The browser can hide decorative footer artwork on short or keyboard-constrained views. |
| Interface symbols | Existing Lucide dependency for the navigation, scope, settings, actions and state icons. The header robot mark and some tile outlines use Lucide equivalents. |
| Typography | System sans-serif and Devanagari fallback stack. Production font availability should be checked on target devices. |

The crops are lossless WebP encodings of the embedded reference pixels. Standalone original artwork, exact official colour values and production rights still require institutional approval. The reference palette uses `#AE071A`, `#750A15`, `#FFFFFF`, `#FCEDEF`, `#242124`, `#E4DADB` and `#FBF8F8`. The desktop shell is dark-outlined, centred and capped at 1000 × 900 px on white. At 600–1023 CSS px the panel uses about 16 px gutters and two columns. Below 600 px it uses the browser viewport, normally with two columns and one below 340 px. The shell compacts on short screens. The main content scrolls internally. The multiline composer grows to four lines, with explicit Send on touch and IME-safe Enter handling on desktop.

## Conversation, language and evidence

The frontend checks chat availability and creates an anonymous session at first send. It captures the message language and script, sends one request at a time and uses a neutral waiting notice until the validated full response arrives. The three locale pills update chrome and the default for the next request. Secondary settings offer Auto and native or Roman output. Explicit Auto is sent in the payload. A pending request retains its captured language and script. Existing replies retain their returned language.

Home and Resume share the active conversation and draft. View history uses browser fragments without putting ownership or message data into the URL. New Chat isolates the next session after confirmation when there is user state. Only the opaque owner handle and expiry are held in same-tab session storage for refresh. The visible transcript and draft remain in memory. On authorised refresh the frontend shows only server-retained assistant replies and labels the history as partial. The server may omit sensitive parameters, original prompts and some turns. Known expiry is distinguished from inaccessible ownership. Explicit deletion calls the owned endpoint and shows success after HTTP 204.

Local Stop discards pending UI results. An accepted request may continue on the server. Retry preserves the visible bubble, original message and language settings. If acceptance was uncertain, the client first checks authorisable history when available. It presents a newly saved answer separately, because the API cannot identify it as the exact interrupted turn. An uncertain retry can resubmit server work. The rate-limit UI honours a readable header or uses a conservative cooldown when the header is unavailable. There is no automatic retry loop.

Answer blocks retain their evidence associations. The fee and historical cutoff layouts use supplied numeric strings. Document items show the supplied requirement class. Scholarship, preliminary eligibility, roadmap, comparison, dates, intake and contacts use the relevant supplied evidence blocks and cited prose where richer fields are unavailable. The browser does not calculate admissions outcomes, aid amounts or net fees. Partial information, historical records, estimates and conflicts are distinguished with text. General portal navigation uses confirmation. Answer citations open approved URLs directly in a new tab. Unknown or unapproved citation URLs remain inert. The archived quotation accompanying some scholarship results is separated from scholarship evidence.

The permanent privacy entry explains temporary ownership, draft and transcript handling and private-data precautions. The composer warns on recognizable identifiers. Existing backend moderation continues to determine scope and safety outcomes. The attachment control opens text-only help without offering a picker or any file processing. Official assistance directs visitors to published sources.

## Verification

- Local FastAPI health and readiness returned 200 at `http://127.0.0.1:8000`. Chat status returned available with deterministic generation. Docker’s Windows named pipe denied this session, but localhost API and database access were available.
- The typed frontend client completed direct, genuine HTTP checks for anonymous creation, cited campus address, typed B.Tech fee, Marathi fee reply via per-message settings, cutoff clarification, out of scope, unverified year and owned deletion. The post-delete owned history request returned 404.
- A separate Chrome check rendered a live fee answer and official citations and displayed confirmation after live owned deletion. The execution environment denied Chrome's direct localhost API connection, so Playwright forwarded that traffic to the genuine loopback service. The deployed direct browser path remains a Phase 6 validation item. Reproduce with `PHASE5_FORWARD_LOOPBACK=1` and `node tests/admissions-browser-live.mjs` after the production build.
- The backend’s non-integration suite passed **130 tests**. Phase 3 passed **154/154**. Phase 4 passed **140/140**, held-out **70/70**, numeric **35/35**, citations **220/220**, and consistency **20/20**. The permanent backend files and workflow were unchanged.
- A read-only database transaction confirmed revision `0003_chat`, **246 facts**, **19,345 chunks**, and **19,345 vectors**. All three existing fingerprints matched. The original Qwen and llama.cpp files remain available on disk. The local inference endpoint was stopped and the deterministic frontend checks did not require starting it.
- Frontend lint, formatting, TypeScript, production build and **10 unit tests** passed. Chrome 158 passed **18 verification groups** using isolated API fixtures, including the eight required viewport widths, short desktop and landscape. The browser checks covered keyboard interaction, dialog focus return and Escape, IME, 44 px Send, 200% root text reflow, language parity, lifecycle and citations. Physical mobile keyboard tests, native browser zoom and screen-reader testing remain unverified.
- Rendered screenshots were compared against the V2 reference. The compact laptop treatment now displays both rows of cards above the composer at 1366 × 768. Mobile reply tables preserve decimal strings on one line at 390 px. The native dialog, Lucide icons and slightly smaller artwork in short views account for residual visual differences. [Representative browser screenshots](PHASE_5_BROWSER_EVIDENCE.webp)

From the repository root, run `docker compose up -d --no-deps --build --wait frontend` in normal Windows PowerShell to refresh the developer preview, then open `http://localhost:3000`. At closure, the existing local container already served the Phase 5 HTML but returned 404 for its new artwork. Health, readiness and chat status all returned HTTP 200 on port 8000. With the existing backend running, a standalone frontend can be started from `frontend` using `npm run dev -- --hostname localhost --port 3000` when that port is free. Keep the configured frontend origin and API base consistent with the current backend CORS allowlist. Run `npm run build` and `node tests/admissions-browser.mjs` for the fixture-driven browser checks. Set `PHASE5_EVIDENCE` to an output directory for screenshots. Run `node tests/admissions-live.mjs` for direct API verification using an authorised synthetic session.

## Phase 6 handover

| Remaining work | Classification |
| --- | --- |
| Save durable reply preferences across browser sessions. The existing language PUT preflight fails across configured development origins. Expose Retry-After or use an agreed same-origin integration path. | Required Phase 6 integration for persistent settings and exact browser retry guidance. |
| Confirm temporary same-tab ownership and recovery rules. Server history does not contain raw prompts or all answers, and several applicant attributes are intentionally filtered out. A complete transcript needs a separate retention decision. | Required integration to validate existing recovery. Expanded retention requires separate approval. |
| Reconcile unknown completion after network failure and decide whether stronger idempotency is required. Local Stop and the stale-response guard only govern the frontend. | Retry semantics require Phase 6 integration. Server idempotency, cancellation and genuine verified streaming are optional backend capabilities. |
| Decide which rich cells and actions must be typed. Current gaps include fee component IDs, cutoff dimensions, roadmaps, branch/placement comparison rows, verified publication dates, typed clarification actions, and net/upfront payment fields. | Required only for the corresponding richer integration. Cited fallback is the Phase 5 path. |
| Current vacancies, deferred historical routes and rounds, working-professional fees, future CAP and final fees, current scheme conditions, and unverified institute originals. | Existing documented data limitations. |
| Keep archived admissions excerpts separate from broad scholarship evidence. Test the documented cases for relevance during later integration and regression. | Existing documented retrieval limitation. |
| The backend provides generic out-of-scope behaviour without a complete multilingual moderation-reason schema. | Optional enhancement with separate backend approval. |
| Confirm institutional artwork and public privacy copy. No file upload, OCR, callback scheduling or live-agent transfer is in scope. | Separate approval required. |
| Run the integrated frontend against the intended deployment origin, test a real mobile keyboard and assistive technology, and verify live source destinations with the final network configuration. | Required production integration and validation. |

## Interaction-state inventory

Let **D/M** denote the same responsive components in the bordered desktop panel and full-viewport mobile shell. The compact mobile layout wraps rows, stacks controls as needed and keeps the composer reachable. **B** identifies browser fixtures, **U** unit or component tests, **L** representative live API checks, **V** rendered visual evidence, and **C** source and contract inspection. Evidence labels identify the type of evidence for the flow and do not imply 74 isolated live tests.

| State · slide | D/M treatment, control or transition | Dependency | Evidence | Status |
| --- | --- | --- | --- | --- |
| S01 · 7 | English welcome, six tiles and idle Send | Shell | B U V | Implemented |
| S02 · 8 | Hindi welcome with the common components and translated labels | Locale dictionary | B U V | Implemented |
| S03 · 9 | Marathi welcome with wrapped Devanagari labels | Locale dictionary | B U V | Implemented |
| S04 · 10 | Red card hover, press and visible keyboard focus | CSS and native buttons | C V | Implemented |
| S05 · 11 | About menu opens five rows without submitting | Topic view | B U | Implemented |
| S06 · 12 | Courses menu opens five programme prompts | Topic view | B U | Implemented |
| S07 · 13 | Admission menu opens five CAP and eligibility prompts | Topic view | B U V | Implemented |
| S08 · 14 | Fee and aid menu preserves five localized prompt IDs | Topic view | B U V | Implemented |
| S09 · 15 | Important Links opens five registry destinations | Source registry | B V | Implemented |
| S10 · 16 | Portal confirmation and Cancel/Escape restore focus | Native dialog and trusted URL | B V | Implemented |
| S11 · 17 | Ask Anything focuses the current composer | Composer | B | Implemented |
| S12 · 18 | Non-blank input enables Send without navigating | Input validation | B U | Implemented |
| S13 · 19 | Input remains reachable in the compact keyboard layout | Dynamic and visual viewport behavior | C, short viewport B | Implemented |
| S14 · 20 | Blank drafts keep Send disabled | Input validation | B U | Implemented |
| S15 · 21 | First send creates one pending turn | Session and send | B | Implemented |
| S16 · 22 | Neutral waiting status with Stop | Complete response API | B V | Alternative |
| S17 · 23 | Waiting until the full validated reply arrives | Complete response API | B V | Alternative |
| S18 · 24 | English answer and official evidence card | Answer contract | B L V | Implemented |
| S19 · 25 | Hindi answers display their returned language and original citations | Answer contract | U C, Phase 4 regression | Implemented |
| S20 · 26 | Marathi answers display their returned language and original citations | Answer contract | L C, Phase 4 regression | Implemented |
| S21 · 27 | Roman and mixed input use backend preferences | Per-message fields | B, Phase 4 regression | Implemented |
| S22 · 28 | Locale switch keeps original messages and new-request settings | Per-message fields | B L | Implemented |
| S23 · 29 | Clarification text and backend-provided follow-up prompts | Answer status and fields | B L | Implemented |
| S24 · 30 | Follow-up uses retained server context | Owned session, sanitized context only | B C | Alternative |
| S25 · 31 | Historical cutoff card renders a reported value and scope text | Historical cutoff block | U C | Implemented |
| S26 · 32 | Fee card shows published amount and cited components | Fee blocks | B U L V | Implemented |
| S27 · 33 | Scholarship rule blocks and conditional status | Scholarship evidence | U C | Implemented |
| S28 · 34 | Conditional estimates or explanatory text without client net-fee calculation | Scholarship example block | U C | Alternative |
| S29 · 35 | Checklist shows supplied requirement labels | Document block values | C | Implemented |
| S30 · 36 | Roadmap displays cited guidance instead of synthesizing typed stages | Admission blocks | C | Alternative |
| S31 · 37 | Branch/placement comparison displays supported text without invented columns | Placement or cited descriptive blocks | C | Alternative |
| S32 · 38 | Verified admission dates/intake and honest unavailable response for vacancies | Scoped backend evidence | B L C | Alternative |
| S33 · 39 | Expandable source rows and claim IDs | Citation schema | B U L V | Implemented |
| S34 · 40 | Approved document opens in a new tab | Source-family URL checks | B U | Implemented |
| S35 · 41 | Scrollable transcript and latest-message shortcut | Client scroll position | C, responsive B | Implemented |
| S36 · 42 | Home retains conversation and Resume restores view | Client view history | B | Implemented |
| S37 · 43 | New Chat requires confirmation with existing user state | Native dialog | B V | Implemented |
| S38 · 44 | Confirmed reset uses a distinct session and rejects stale replies | Session and frontend request identity | B | Implemented |
| S39 · 45 | Paperclip opens information without a file input | Frontend help | B | Implemented |
| S40 · 46 | Future staged file | Upload capability absent | C | Future only |
| S41 · 47 | Future file removal | Upload capability absent | C | Future only |
| S42 · 48 | Future file validation | Upload capability absent | C | Future only |
| S43 · 49 | Future file processing | Upload capability absent | C | Future only |
| S44 · 50 | Future file analysis | Upload capability absent | C | Future only |
| S45 · 51 | Future file failure | Upload capability absent | C | Future only |
| S46 · 52 | Stop waiting locally and discard late result from UI | Abort and frontend request identity | B | Alternative |
| S47 · 53 | Connection error preserves the question and warns of uncertain completion | Transport error | B V | Implemented |
| S48 · 54 | Busy/rate-limit shows guarded Retry and official portal | 429/503 handling and cooldown | B | Implemented |
| S49 · 55 | Retry reuses the question bubble and reconciles available history | Owner history; no server deduplication | B | Alternative |
| S50 · 56 | Unavailable information shows status and no invented fact | Answer status | B L | Implemented |
| S51 · 57 | Conflict badge and returned limitations | Answer status | B | Implemented |
| S52 · 58 | Out-of-scope reply stays within admissions | Answer status | B L | Implemented |
| S53 · 59 | Existing refusal or historical/eligibility alternative | Existing backend restrictions | C, Phase 4 regression | Alternative |
| S54 · 60 | Published MMCOE help with a verified institutional link | Contact blocks and registry | L C | Implemented |
| S55 · 61 | Permanent privacy warning and preventive private-input handling | Client validation and backend privacy rules | B C | Implemented |
| S56 · 62 | Narrow welcome reflows without horizontal page overflow | Responsive CSS | B V | Implemented |
| S57 · 63 | Keyboard focus, dialog trapping and cause-specific status semantics | Native browser controls | B C | Implemented |
| S58 · 64 | Long Devanagari text and same five prompt IDs | Locale dictionary and wrapping | B U V | Implemented |
| S59 · 65 | Refresh restores available owned assistant answers only | Owner handle and authorized history | B L | Alternative |
| S60 · 66 | Known expiry returns to a fresh welcome | Explicit expiry plus owner checks | B | Implemented |
| S61 · 67 | Relevant question with incidental profanity reaches ordinary flow | Existing backend scope rules | C and Phase 4 evidence | Implemented |
| S62 · 68 | Abuse uses existing scope guidance where classified | Existing generic backend status | C | Alternative |
| S63 · 69 | Secret or instruction request displays existing out-of-scope reply | Existing backend safeguards | C, regression | Implemented |
| S64 · 70 | Mixed request preserves in-scope handling available from backend | Existing backend intents | C | Alternative |
| S65 · 71 | Length warning retains the full draft and disables Send | Code point and body byte checks | B U | Implemented |
| S66 · 72 | Offline entry keeps portal navigation and visible retry | Chat status | B V | Implemented |
| S67 · 73 | Pending reply keeps its settings after a locale change | Captured message payload | B | Implemented |
| S68 · 74 | Confirm new chat while waiting and isolate late response | Local identity and new session | B | Implemented |
| S69 · 75 | Repeated input events create one visible pending turn | Client guard | B | Implemented |
| S70 · 76 | Expiry while sending can keep or discard unsent draft | Client session expiry | C | Implemented |
| S71 · 77 | Partial evidence shows separate limitations and applicable sources | Typed status, blocks and citations | B U V | Implemented |
| S72 · 78 | Privacy dialog and confirmed owned deletion | DELETE, then 204 | B L V | Implemented |
| S73 · 79 | Three primary locale pills and secondary Auto/script controls | Per-message parameters | B V | Implemented |
| S74 · 80 | Four-line composer, wrapping and IME handling | Browser textarea and viewport | B | Implemented |

## Acceptance matrix

The assessment uses the authorized Phase 5 alternatives and future-only scope. Production asset rights and public wording remain approval dependencies.

| Criterion | Status | Evidence |
| --- | --- | --- |
| P5-01 | PASS | Origin, clean master and baseline SHA confirmed. |
| P5-02 | PASS | Backend and Compose files unchanged. Existing suite, Phase 3/4 benchmarks and all three corpus fingerprints passed. |
| P5-03 | PASS | V2 shell, responsive rules and capability gates implemented and visually compared. |
| P5-04 | PASS | Six cropped production-build assets with slide/media provenance and outstanding rights recorded. |
| P5-05 | PASS | Shared palette, spacing, borders, typography, focus and state styling. |
| P5-06 | PASS | Original college identity, footer image, motto, campus and mascot preserved. |
| P5-07 | PASS | Centred, bordered panel at 1024 CSS px and above. |
| P5-08 | PASS | 768 px viewport with 16 px gutters and two columns. |
| P5-09 | PASS | 360, 390, and 430 px full-width viewport checks. |
| P5-10 | PASS | 320 px one-column rendering, 844 × 390 landscape and 1280 × 480 short-height checks. |
| P5-11 | PASS | Actual desktop and mobile screenshot inspection. Original cropped artwork with documented icon differences. |
| P5-12 | PASS | Internal main scroll with separate composer and trust strip. Browser viewport containment checks. |
| P5-13 | PASS | Welcome hero, six cards, composer and institutional shell rendered. |
| P5-14 | PASS | Browser and component tests assert six stable cards in the approved order. |
| P5-15 | PASS | Browser and locale component tests verify all 20 entries and four menus. |
| P5-16 | PASS | Five checked registry destinations, safe URL tests, browser confirmation and focus return. |
| P5-17 | PASS | Home, Resume, Back and Forward verified with browser fixtures. |
| P5-18 | PASS | Confirmed isolation of pending replies and a fresh conversation tested in browser. |
| P5-19 | PASS | English labels and welcome verified in the browser. |
| P5-20 | PASS | Hindi labels and welcome verified in the browser. |
| P5-21 | PASS | Marathi labels and both desktop and mobile welcome verified. |
| P5-22 | PASS | Three pills, secondary settings, locale changes and pending response settings verified. |
| P5-23 | PASS | Auto and Roman output captured in tested request payload and API type. |
| P5-24 | PASS | Locale parity unit tests, browser language switching and Marathi mobile reflow. |
| P5-25 | PASS | Right-aligned user bubbles and white assistant cards inspected on desktop/mobile. |
| P5-26 | PASS | Shift+Enter, multiline and IME checks in Chromium, with native keyboard accommodation implemented. |
| P5-27 | PASS | Character and byte tests, blank handling and repeat-click browser regression. |
| P5-28 | PASS | Runtime-validated frontend API client exercised by unit tests and real HTTP. |
| P5-29 | PASS | Neutral pending to complete response and server-scoped answer status rendering. |
| P5-30 | PASS | Typed clarification and follow-up on the active conversation. No invented chip actions. |
| P5-31 | PASS | Local Stop, network retry and same-bubble rendering verified. New Chat isolates late results. |
| P5-32 | PASS | In-memory draft and transcript, minimal owner handle, partial history and expiry checks. |
| P5-33 | PASS | Amount and reported cutoff columns follow backend values. Missing dimensions stay in cited text. |
| P5-34 | PASS | Conditional guidance, example amount and eligibility block treatments without client inference. |
| P5-35 | PASS | Document labels and cited roadmap/branch evidence fallbacks are available with the existing contracts. |
| P5-36 | PASS | Partial, conflicting, historical and unavailable status text distinctly rendered. |
| P5-37 | PASS | Block associations, source disclosure, safe URLs and live official citation rendering. |
| P5-38 | PASS | Exact decimal strings and tested fallback for missing typed values. |
| P5-39 | PASS | Browser checks for offline entry, lost response, guarded retry and busy state. Typed transport error handling. |
| P5-40 | PASS | Scoped answer presentation and preventive privacy warning. Existing backend moderation and guarantees preserved. |
| P5-41 | PASS | Separate privacy and delete dialogs. Owned deletion verified via real HTTP and browser fixtures. |
| P5-42 | PASS | Paperclip help has no file input. S40–S45 remain explicitly future-only. |
| P5-43 | PASS | All 74 V2 states mapped individually above, including approved alternatives and future-only states. |
| P5-44 | PASS | Actual rendered Chrome screenshots checked against the deck. Representative images below. |
| P5-45 | PASS | Ten viewport configurations, three locales, focus return, keyboard/IME, text reflow and Send touch geometry checked. Physical-device and assistive-technology verification remain outstanding. |
| P5-46 | PASS | Frontend suite, browser fixture suite, real API smoke and backend regressions recorded. |
| P5-47 | PASS | Three live database fingerprints match. Report and Phase 6 handover included. |
| P5-48 | PASS | GitHub master was verified at implementation commit `dc12a15`. Ingestion, backend, frontend and Compose all passed on that exact commit. Phase 5 scope was preserved. |

**Phase 5 acceptance is 48/48 (100%) within the authorised scope.** GitHub run `48486660696` passed all four jobs for implementation commit `dc12a150939ffb9eb6d9f9b99c264f10df0acf44`. Production approvals and Phase 6 integration remain as listed in the handover. [Implementation CI](https://github.com/Atharva2007create/MMCOE-Vector/actions/runs/48486660696)

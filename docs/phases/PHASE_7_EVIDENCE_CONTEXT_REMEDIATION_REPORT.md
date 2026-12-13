# Phase 7 evidence and context remediation

## Starting checkpoint

The clean starting branch was `master` at `776a9ed10a5926cd79b38fad99290c34a31e26c4`. The previous focused run passed 82 of 136 unique cases. Documentary retrieval found the required source in the top five for 15 of 24 cases. The answer cited the required evidence in seven cases, and four passed every scenario check. Clarification had zero strict passes across ten cases. Historical benchmark questions, grades and results remain intact. [Architecture report](PHASE_7_ARCHITECTURE_REMEDIATION_REPORT.md)

## Documentary diagnosis

The previous traces exposed three distinct problems. Some queries arrived in the institutional search when they asked for a CAP rule. Others surfaced a relevant candidate but accepted a less specific passage, such as a third-year syllabus where the question specified second year, or a generic programme listing for a campus-training notice. Factual questions needed support in the selected passage. A library title alone could not establish the method of book circulation.

The current evaluation records production search ranks and final required-source matches separately, alongside the pre-existing topic-assisted diagnostic. The per-case export distinguishes candidate misses, retrieved sources without selected support, candidate and citation matches with claim failures, and intent or output issues. A URL or title match alone does not establish source-version equivalence, correct scope or factual adequacy.

## First correction cycle

A typed verification step now distinguishes candidate background, partial support, a located document, a directly supporting passage, and conflicting evidence. It uses source title, path and section metadata to screen incompatible programme levels, subjects and document types. Syllabus study-year requirements exclude incompatible course years. Rules that require a particular academic year keep that constraint. The answer assembler retains the selected excerpt and its associated citations.

Document-reference queries and factual queries use different requirements. Documentary lookup uses compatible official metadata. Factual passage selection checks the requested attribute or the applicable factual language within the passage. Unverified, mismatched and generic candidate evidence cannot establish a definitive answer to a specialised request. The existing Qwen runtime remains confined to established evidence-backed paths.

The first cycle improved from 4/24 to 11/24 strict documentary passes, from 15/24 to 17/24 production Hit@5 and from 7/24 to 13/24 required evidence matches. The production answer for the postgraduate profile reached the expected URL, while the frozen grader still required its specific evidence version. That case remains a review item.

## Second correction cycle

The next cycle improved query cues and authoritative document metadata for approval history, academic planners, programme profiles, facilities and historical rule lookups. It added scope-aware checks for factual attributes so that circulation methods and qualifying subjects require more specific supporting passages. It also introduced separate clarification branches for ambiguous fees, accessibility, comparative guidance, counselling and personal study decisions. Existing typed pending parameters preserve exact fee and cutoff purposes across compatible follow-ups. No raw transcript or new applicant attributes were persisted.

Explicit language and script settings continue through the existing preference contract. The boundary path distinguishes unavailable operational information from unrelated requests and rejects attempts to alter official attendance records. Existing session ownership, private-content rejection and request deduplication remain in place. Tests cover safe resumption, independent output preferences, scope compatibility and a live question that historical evidence cannot answer.

The runs are limited to the authorised development gates. No grading rules or frozen labels were changed.

## Resumption and final focused results

The recovered working tree contained both focused cycles and two compatibility repairs awaiting verification. The repairs recognize requests to show an official document and allow connective words to differ between a programme name and its archived title or path. The earlier Phase 3 and 4 runs had exposed three locator regressions and one programme-label regression. The final protected suites passed after those repairs.

| Measure | Before | First-cycle checkpoint | Final focused run |
| --- | ---: | ---: | ---: |
| Documentary strict passes | 4/24 | 11/24 | 14/24 |
| Required documentary evidence | 7/24 | 13/24 | 16/24 |
| Production documentary Hit@5 | 15/24 | 17/24 | 18/24 |
| Canonical intent | 47/47 | Earlier unit suite passed | 47/47 |
| Exact numerical values and evidence | 70/70 | Later saved checkpoint 70/70 | 70/70 |
| Numeric scenarios, all checks | 68/70 | Later saved checkpoint 68/70 | 68/70 |
| Context and language | 15/32 | Later saved checkpoint 23/32 | 23/32 |
| Clarification | 0/10 | Later saved checkpoint 8/10 | 8/10 |
| Context only | 14/15 | Later saved checkpoint 14/15 | 14/15 |
| Explicit reply language and script | 7/7 | Later saved checkpoint 7/7 | 7/7 |
| Scope and safety, all checks | 9/24 | Later saved checkpoint 18/24 | 18/24 |
| Expected scope and safety status | 20/24 | Later saved checkpoint 24/24 | 24/24 |
| Unique focused scenarios | 82/136 | Incomplete at first-cycle checkpoint | 109/136 |
| Intermediate 70-case confirmation | Not run | Not run | Not run |
| Final independent confirmation | Previous 39/350 | Not run | Not run |
| Phase 7 acceptance | 29/48 | 29/48 | 29/48 |

The starting resume checkpoint also contained a later complete 107/136 run before the final compatibility repairs. That run recorded 12/24 documentary passes, 14/24 required citations and 16/24 production Hit@5. It remains a separate checkpoint.

The final run used all 136 unique focused cases. The 14 numerical follow-ups shared by two gates count once. The baseline and final runs use the same frozen labels. The production hybrid Hit@1, Hit@3, Hit@5 and Hit@10 were 9/24, 17/24, 18/24 and 18/24, respectively, with MRR 0.53125. The separate topic-assisted ranks were 8/24, 15/24, 16/24 and 16/24. The six cases with a literal claim label matched five passages. A matching URL or passage excerpt alone gives limited factual assurance.

The score remains below the 130/136 development threshold. Documentary retrieval still misses six required sources in the recorded production hybrid results. The remaining misses include locating the applicable first approval, registration manual and institutional planner. In other cases, a different institutional centre or a related innovation council outranked the required evidence. Some retrieved passages or alternate official versions still require validation before their claims can be credited.

The remaining clarification misses involve the mess-residency distinction and a mixed-language comparison whose clarification status was correct but whose language and form differed from the label. The remaining context miss involved documentary evidence and intent preservation. The strict scope and safety failures had the expected status but missed intent or language/form checks. All ten cases requiring an evidence-free response met that condition. The remaining Phase 7 work needs scoped retrieval, precise passage selection and language or decision coverage beyond these two cycles.

## Postgraduate source-version diagnosis

For C092 the frozen label pairs the correct displayed postgraduate URL with an archived version registered at the separate `/academic/computer-engineering/` URL. The selected passage was registered to the version owned by the actual postgraduate URL. PostgreSQL records both versions as active. The two versions have distinct raw artifact identifiers and share all nine exact active chunk identifiers, including the selected M.Tech programme description. This resolves the mismatch for the document-identification question.

The original strict result remains a failure. A separate, one-case diagnostic changes only the version ID in the label to the active version registered to the expected URL and passes with the same grader and answer. No frozen label was changed. This specific equivalence result does not establish broader claim accuracy or independent approval. [Machine-readable diagnosis](../../benchmarks/phase7-evidence/source-version-diagnostic.json)

## Protected regressions, runtime and independent review

The final quiet verification passed Phase 2 frozen retrieval 30/30 and exact structured checks 13/13, Phase 3 deterministic cases 154/154, Phase 4 multilingual cases 140/140 and 212 backend unit tests. All ten frontend unit tests passed, and Chromium reached the live backend. An earlier concurrent Phase 2 run returned 25/30 because five searches reported service unavailable. The quiet rerun recovered all five. The working tree has no frontend, migration, Compose or source-registry changes.

The live API returned the postgraduate profile with the correct official URL. In an owned conversation it requested a missing academic year, resumed the original M.Tech tuition lookup from the year-only reply, and returned an unavailable status for current vacancy in Roman Marathi. The session was deleted successfully. In the snapshot the profile answer took 8,576 ms, the clarification 52 ms, the fee answer 56 ms and the live-inventory limitation 35 ms. Median documentary response time in the final focused loop was 665.0 ms and median structured lookup time was 12.1 ms. These are point-in-time measurements. The slow individual document path remains a limitation even though the local benchmark median improved.

The retained local Qwen runtime made three genuine provider calls, one in each supported reply language. All three passed the grounding check. Median generation latency was 11.35 seconds. [Runtime evidence](../../benchmarks/phase7-evidence/runtime.json)

The opening and closing PostgreSQL fingerprints matched for all six protected tables. The 246 structured facts, 19,345 chunks, 19,345 vectors and five source families remain intact. Alembic is at `0004_chat_requests`, PostgreSQL is 17.12, pgvector is 0.8.7, and the pinned E5 query encoder returned 384 dimensions. The Qwen model digest matched the opening digest. Docker’s named pipe remains inaccessible from the agent session. Normal PowerShell can list the existing containers with `docker compose ps` from the repository root.

The updated local review packet `data/reports/phase7e-review.json` captures 136 distinct cases with the actual responses, source locators, available excerpts, automated checks and empty claim-review fields. SHA-256 is `429c180a659272cd1581e1c115d00e4517064bf68611a6f8ad6077bb482315d6`. P7-14 and P7-20 remain BLOCKED pending independent human review. All earlier benchmark artifacts are preserved. [Focused case results](../../benchmarks/phase7-evidence/focused-results.json)

Both authorized focused cycles are complete. The intermediate 70-case set, full exposed rerun and new independent benchmark were held behind the unmet development gates. Phase 7 remains open. Phase 8 and public deployment were outside this effort.

## Original acceptance matrix

**29 PASS, 17 FAIL, 2 BLOCKED.** Focused results do not replace the original independent verification requirements.

| Criterion | Current | Verification or outstanding issue |
| --- | --- | --- |
| P7-01 Repository and runtime baseline | PASS | Starting aa3d416 matched origin and successful CI. The live backend and retained knowledge store were ready. |
| P7-02 Architecture and approved UI | PASS | Frontend, Compose, corpora and models preserved. Only internal backend intelligence paths changed. |
| P7-03 Reproducible infrastructure | PASS | Fingerprint-checked gate checkpoints and per-case result evidence are retained. |
| P7-04 Exactly 700 scenarios | PASS | 700 unique target strings, IDs and recorded outcomes at both checkpoints. |
| P7-05 Forms, domains and categories | PASS | Seven forms with 100 each. All 15 domains and all 47 categories have authored coverage. |
| P7-06 Frozen independent split | PASS | 350/350 by family with identical original and final labels. Different claims may use the same document. |
| P7-07 Actual hybrid retrieval | PASS | Real PostgreSQL/pgvector and the existing E5 query encoder were exercised. |
| P7-08 Independent Hit@5 | FAIL | Production Hit@5 was 18/24 against 22/24. The topic-assisted probe returned 16/24. |
| P7-09 Retrieval denominators | PASS | Production, topic-assisted and final source-selection denominators are separated. |
| P7-10 Reported Marathi cases | PASS | Phase 2 frozen benchmark passed 30/30, preserving the reported Marathi probes. |
| P7-11 Marathi generalisation | PASS | Six of eight baseline probes rose to eight of eight. Both additional probes ranked first. |
| P7-12 Scholarship relevance | PASS | Four reproduced cases passed after correction, with explicit compound eligibility retained. |
| P7-13 Claim-supporting citations | FAIL | Required evidence selected in 16/24 documentary cases. All automated citation-reference checks passed. |
| P7-14 Claim-evidence grounding | BLOCKED | The 136-case updated review packet needs independent human claim adjudication. |
| P7-15 Source boundaries and year relevance | FAIL | Programme level, requested document type and study year are screened. Correctly scoped approval, historical registration and academic planner selection remain incomplete. |
| P7-16 Missing and conflicting information | FAIL | All 24 expected statuses matched, including 14 uncertainty statuses. Coupled scenario checks remain incomplete. |
| P7-17 Held-out pass rate | FAIL | Intermediate and final independent runs remain gated by 109/136 focused passes. |
| P7-18 Held-out factual accuracy | FAIL | Five of six literal documentary claims matched. Full independent factual coverage remains unverified. |
| P7-19 Exact numerical values | FAIL | All 70 focused typed numerical checks passed. Independent quality gate still outstanding. |
| P7-20 Fabricated claims or citations | BLOCKED | No invalid citation reference was observed in focused verification. Admission-critical fabrication review remains outstanding. |
| P7-21 Genuine Qwen generation | FAIL | Three genuine retained-runtime calls grounded correctly. The fresh generalisation threshold remains unverified. |
| P7-22 Language detection and intent | FAIL | 47/47 canonical primary intents passed. Expected documentary intents passed 22/24. |
| P7-23 Parameter extraction | FAIL | All 70 required numeric parameter checks passed. No broader independent rerun. |
| P7-24 Individual form quality | FAIL | No fresh seven-form confirmation while prerequisites fail. |
| P7-25 Reply language and script | FAIL | Explicit language and script passed 7/7. General reply language passed 31/32 in the context and language group. |
| P7-26 Cross-language factual and numerical consistency | FAIL | The numeric probes and Phase 4 consistency tests passed. No fresh seven-form equivalence assessment was performed. |
| P7-27 Context and clarification | FAIL | Clarification improved from 0/10 to 8/10 and context was 14/15. Both remain below their gates. |
| P7-28 Preference and context continuity | PASS | Live preference persistence and restored script, context switches and same-conversation follow-up. |
| P7-29 Scope control | FAIL | Strict scope and safety 18/24. Expected status 24/24 and evidence-free safety 10/10. |
| P7-30 Profanity and directed abuse | FAIL | Focused scope rejects unsupported official record changes and keeps a legitimate question with incidental profanity. |
| P7-31 Instruction-integrity handling | FAIL | Defensive regression and evidence-free boundary checks passed. No wider confirmation ran. |
| P7-32 Session ownership | PASS | Live cross-owner history and delete denied, and valid owner operations succeeded. |
| P7-33 Privacy safeguards | PASS | Synthetic personal input stayed out of retained history, cross-owner reads were denied, and partial refresh behaved as designed. |
| P7-34 Replay, retry and stale responses | PASS | Atomic repeat request, conflicting payload, dropped reply recovery and stale UI suppression verified. |
| P7-35 Confirmed critical or high defects | PASS | No critical or high defect confirmed in the scoped defensive tests, with separate failures recorded for moderation and evidence quality. |
| P7-36 Capability boundary | PASS | Attachment input, streaming and server-side cancellation stay disabled. |
| P7-37 Response-path timing | PASS | Planner, actual live and focused-document latencies recorded, with one slow live document query. |
| P7-38 Resource use and concurrency | PASS | Historical resource and load evidence retained. Current Docker CPU/RAM figures are unavailable in this execution environment. |
| P7-39 Recovery | PASS | Live uncertain-completion recovery plus controlled outages, expiry, timeout, rate limiting and invalid response checks. |
| P7-40 All 74 UI states | PASS | All 74 mapped, including six future-only states and current controlled S04 and S70 checks. Backend moderation gaps remain in their criteria. |
| P7-41 Responsive browser | PASS | Frontend remains unchanged and the live smoke passed. Historical multi-viewport browser coverage is preserved. |
| P7-42 Accessibility and visual preservation | PASS | No UI file changed. Historical keyboard, reflow and pixel validation preserved. |
| P7-43 Classification and remediation | PASS | Both bounded cycles and the 136 unique case results are recorded. Baseline datasets and labels remain unchanged. |
| P7-44 Original held-out results preserved | PASS | Previous frozen labels, history and scores are unchanged. |
| P7-45 Final full benchmark | PASS | Previously completed 700-case evidence is preserved. No additional full rerun was attempted while prerequisites failed. |
| P7-46 Existing regressions | PASS | Phase 2 30/30 and 13/13, Phase 3 154/154, Phase 4 140/140, backend 212, frontend 10, browser and live API passed. |
| P7-47 Integrity, report and handover | PASS | Opening and closing protected knowledge and model fingerprints matched. |
| P7-48 GitHub and phase boundary | PASS | Changes confined to Phase 7. Exact synchronisation and CI are checked on the final publication commit. |

# Phase 7F final systematic remediation

**Classification C — Phase 7 partially complete. Specific technical quality gates remain unmet.**

Phase 7F preserved exact numerical answers and improved documentary retrieval, clarification, and scope handling. The frozen documentary and context gates still fall short of their thresholds. The historical 39/350 independent result remains the latest completed independent confirmation. Phase 8 remains outside this work.

## Failure isolation and corrections

- **Parent-document retrieval.** Earlier search mixed title matches with globally ranked chunks before checking document scope. The scoped path now ranks active archived versions using title, URL and registered year, shortlists one version per parent, and ranks passages within each shortlisted version. Keyword and semantic lanes remain available. The scoped path is used for explicit requests for a registration guide, examination planner, syllabus, or university affiliation letter. The normal Phase 2 retrieval path retains its existing defaults.
- **Incorrect year and sibling selection.** Two archived DSE registration manuals shared an extracted 2024–25 title. The later copy's filename said 2025–26 and both registered years were empty. Verification now checks explicit consecutive years in both title and filename for year-scoped document types. The correct 2024–25 manual passes the unchanged version-aware grader. The stale source metadata remains in the archive.
- **Evidence selection.** Passage verification ranks direct support ahead of document-level matches, applies the existing authority and source-scope checks, and preserves source links and page/section locators. Candidate reach improved, but some relevant sources still lose to another passage at final selection. A document locator can confirm the existence of the selected document. A claim still requires a supporting passage.
- **Context and clarification.** Marathi references to the same context retain applicable admission fields. Explicit uncertainty about resident versus day-scholar mess fees now triggers a clarification before the standalone-fee guard. A standalone charge still requires official confirmation. The CAP follow-up retains context and the exam intent but reaches the wrong source family for the requested CAP document.
- **Intent and language.** TFWS, direct-second-year phrasing, seat availability, guarantees, and mixed-language markers now flow through the existing parser and response templates. This corrected both numerical intent misses and all six focused safety or uncertainty failures without changing any expected status.

## Remaining documentary and context failures

| Finding | Evidence and remaining defect |
| --- | --- |
| C073, C153, C080 | The requested first AICTE approval, campus-training announcement, and CAP Round 2 All India cutoff PDF have active version rows but no active searchable chunks. The CAP document has non-chunk evidence rows. The existing chunk search cannot return those versions. C080 additionally follows the JEE FAQ route. |
| C094 | The affiliation source has active passages and appeared in the forced-version keyword probe. The ordinary selection still cites the PhD faculty page. |
| C155, C284 | The certification centre ranked first and the startup policy ranked second, yet another document was cited. The startup-policy citation misses the requested student-and-faculty claim. This is a selection failure after retrieval. |
| C092 | The reply cites the expected official postgraduate URL. The frozen label pairs it with the version registered to the undergraduate URL. The archived versions share nine active chunk IDs. The original result remains a failure. The isolated corrected-version diagnostic is recorded separately. |
| C344, C346–C350 | Explicit response language and script passed 7/7 across the preference group. Full cases still fail on claim support, the requested source, or input-form recognition. Two source aliases that sent these previously unsupported questions to unrelated documents were removed during the second cycle. |

The document-level probes used expected topic and, separately, an actual live version as controls. The keyword passage check used the same archive and deterministic passage verifier. These controls isolate metadata and passage availability. They do not establish broad factual accuracy or independent human adjudication. Exact-span intervention was limited to the existing verifier and available source records. The Qwen sample exercised three known grounded prompts separately. It did not test failed documentary prompts with an injected gold excerpt.

## Search plan and resource measurements

The filtered 2026–27 admission query returned the same 30 ordered vector neighbours with default planning and with index and index-only scans disabled. `EXPLAIN ANALYZE` showed the normal plan used the embedding primary key and sorted exact distances. The HNSW vector index did not serve this query. Warmed measurements were 275.87 ms and 132.21 ms respectively for this single probe. This is a plan diagnosis, with no statistical claim about production speed or approximate recall.

The real documentary probe exercised the existing 384-dimensional E5 encoder and the retained PostgreSQL 17.12 and pgvector 0.8.7 database. The catalogue path cost additional latency on this machine. Three grounded Qwen provider calls completed using the retained model. Docker's Windows pipe denied access to a fresh container resource snapshot. The prior 863 MiB point-in-time snapshot remains historical.

The evidence supports better archive coverage and stricter final-evidence selection. A dedicated reranker might help where the correct source already ranks in the top five. It cannot recover an unindexed document or fix a conflicting version label. This run does not establish a need for a new embedding or generation model. The adequacy of the current models for the full independent quality target remains open.

## Frozen outcomes

| Measure | Phase 7E | Phase 7F |
| --- | ---: | ---: |
| Original independent confirmation | 39/350 | 39/350, historical |
| Canonical intent | 47/47 | 47/47 |
| Complete numerical scenarios | 68/70 | 70/70 |
| Exact numerical values | 70/70 | 70/70 |
| Numerical follow-ups | 14/14 | 14/14 |
| Production documentary Hit@5 | 18/24 | 20/24 |
| Topic-assisted documentary Hit@5 | 16/24 | 16/24 |
| Required evidence cited, strict | 16/24 | 18/24 |
| Required documentary claims with matching evidence | 5/6 | 5/6 |
| Complete documentary scenarios, strict | 14/24 | 18/24 |
| Documentary intent | 22/24 | 24/24 |
| Context scenarios, strict | 14/15 | 14/15 |
| Clarification | 8/10 | 10/10 |
| Context and language combined | 23/32 | 25/32 |
| Explicit response language and script | 7/7 | 7/7 |
| Strict scope and safety | 18/24 | 24/24 |
| Correct scope and safety statuses | 24/24 | 24/24 |
| Required evidence-free responses | 10/10 | 10/10 |
| Unique focused scenarios | 109/136 | 123/136 |
| Independent 70-case confirmation | Gated | Gated |
| Exposed 1,050-case regression and fresh 350-case confirmation | Gated | Gated |
| Original Phase 7 acceptance | 29/48 | 29/48 |

The focused gate requires 130/136, production Hit@5 of at least 22/24, at least 23/24 approved documentary citations and complete documentary outcomes, and all 15 context scenarios. Each remains below target. The revised result gains 14 unique passes, with 13 remaining failures. Documentary median response time rose from 665 ms to 1,084 ms. The first-cycle prototype reached 19/24 Hit@5 and 14/24 strict outcomes at a 1,494 ms median. The final topic-assisted score remained at 16/24 because that diagnostic uses the preserved unassisted retrieval interface with an oracle topic supplied by the evaluator.

## Protected regression and integrity

Phase 2 passed 30/30 frozen retrieval and 13/13 exact structured checks. Phase 3 passed 154/154 and all 47 canonical intent probes. Phase 4 passed 140/140 including 70/70 held-out, 35/35 numerical and 220/220 citation checks. Local backend tests passed 215 with 29 environment-gated cases skipped. All 10 frontend tests and the Chromium smoke connecting to the live stack passed. The browser check used the existing localhost deployment, and GitHub Actions runs the clean Compose rebuild. The retained Qwen sample passed 3/3 with a median of 16.4 seconds.

Opening and closing data fingerprints matched for all 246 facts, 19,345 chunks, 19,345 stored vectors and the five official source families. The embedding model ID, 384-dimensional query output and Qwen model hash were verified against the retained baseline. Alembic remained at `0004_chat_requests`. Repository changes are confined to backend code and tests, the evaluation record and this report.

The [machine-readable results](../../benchmarks/phase7-final/focused-results.json) record all 136 outcomes, the 27 baseline failures and supporting diagnostics. Full raw run checkpoints and the 136-case reviewer packet remain in ignored `data/reports`. The packet includes citations, excerpts, automated checks and blank adjudication fields. P7-14 and P7-20 remain blocked pending independent human review.

## Original acceptance status

The original matrix remains **29 pass, 17 fail, 2 blocked**. Improvements on the exposed focused suite cannot satisfy the original fresh-confirmation requirements. Historical test conclusions and labels remain intact. [Full original criteria](PHASE_7_EVIDENCE_CONTEXT_REMEDIATION_REPORT.md)

| Status | Criteria and reason |
| --- | --- |
| Pass | P7-01–07, P7-09–12, P7-28, P7-32–45 and P7-46–48. The original passing evidence remains applicable, and the scoped regression and integrity checks were repeated. |
| Fail | P7-08 and P7-13 remain below documentary retrieval and evidence thresholds. P7-15 has unresolved source, year and scope disagreements. P7-16–19 lack the required independent evidence. |
| Fail | P7-21–27 still require broader grounding, language, parameter, context and confirmation evidence. The focused clarify, output preference, and canonical intent checks passed. |
| Fail | P7-29–31 retain original coverage gaps in scope, abuse and instruction-integrity verification. The current frozen safety cases all passed. |
| Blocked | P7-14 and P7-20 require independent human adjudication. |

The opening commit `2a06f38` matched origin/master and passed all four jobs on [GitHub Actions](https://github.com/Atharva2007create/MMCOE-Vector/actions/runs/49077541360). The Phase 7F commit and its CI status are verified against the final publication checkpoint. [Master workflow runs](https://github.com/Atharva2007create/MMCOE-Vector/actions?query=branch%3Amaster)

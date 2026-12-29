# Phase 7 Stage 4 | Paired evidence and language correction

**Decision: reject promotion. Stage 4 and Stage 3 remain open.** Starting point 671b2f0 on master. No application files changed. The two candidates run locally in a separate benchmark process against the baseline service. The user-facing route remains deterministic. No Stage 3 selector, hosted inference, new embeddings, model changes, live data collection or knowledge writes. Cost US$0.

## Frozen results

| Strict panel | Public control | First private variant | Section-aware variant |
|---|---:|---:|---:|
| Grounding | 12/70 | 16/70 | 16/70 |
| Parameters | 45/70 | 65/70 | 65/70 |
| Behaviour | 57/70 | 69/70 | 70/70 |
| Intent control | 67/70 | 67/70 | 67/70 |
| Combined | 181/280 | 217/280 | 218/280 |
| Required source on grounding | 30/70 | 32/70 | 32/70 |
| Literal on matched source | 19/70 | 16/70 | 16/70 |
| Expected grounding status | 62/70 | 46/70 | 46/70 |
| Grounding input form | 48/70 | 70/70 | 70/70 |

All four sets are exposed historical components. IDs and fixture SHA-256 were checked against the archived manifest. The public control reproduced every stored pass/fail. The unchanged evaluator requires the official version, valid block citation, original literal after folding, and other applicable checks. The combined score has no new acceptance threshold. A citation to an official domain alone does not prove a claim.

[All per-case changes and review flags](../../benchmarks/phase7-stage4/comparison.csv) · [Check totals and ID lists](../../benchmarks/phase7-stage4/comparison.json) · [Review protocol](../../benchmarks/phase7-stage4/REVIEW.md)

## What changed and what failed

- The private locator increases the default bounded lookup from five to 15 results and caps explicit limits at 20. It checks department paths, explicit programme and CAP/DSE conflicts, year metadata and titles. It rejects root pages and tied departments, filters unsafe lines and carries a short preceding heading where available. The second variant weights section and title matches, preserves short safe table rows and recognises English interrogatives before Indic text. Post-filtering still uses the existing service scope and evidence rules. These heuristics do not resolve every alias or ambiguous title. A conflict or insufficient match can remove a correct candidate.
- Archive location excerpts carry an explicit limitation. The 70 expected version references comprise 68 UNVERIFIED and two PARTIALLY_VERIFIED. No parent was upgraded. These scores cannot certify current admissions answers. Some responses still return a different official page. Do not expose the candidate or use these archive hits for current advice.
- The private language detector distinguishes embedded technical names and English question framing. It adds Hindi and Marathi signals for requests and rejection scenarios. The change preserves the application's follow-up state and sensitive-slot suppression. All 20 new parameter passes are form corrections. Cases 21, 28, 35, 42 and 49 still lose the seat in returned memory after first-person Marathi phrasing. The direct planner extracted the seat in the opening investigation. Retaining a potentially personal category to satisfy the scorer is unsafe.
- Behaviour gained 13 cases with no final losses. The first variant lost behaviour-49 on English framing, recovered in the second. All 49 no-evidence and 21 numeric follow-ups passed. Intent 42, 46 and 47 still fail and were left outside remediation.
- Strict grounding gained 09, 10, 16, 29, 51, 64 and 66. It lost 04 and 32 on excerpt selection and 50 on a generic workshop title with competing sources. Required-source gains were 24, 29, 42, 64 and 65, losses 02, 45 and 50. Literal gains were only 29 and 64. Literal losses were 02, 04, 32, 45 and 50. The net strict increase relies on fixing input form. It does not establish better factual grounding.

### Opening cohorts traced through the section-aware variant

| Opening failure | Observed point of loss | Outcome |
|---|---|---|
| 32 answered without supporting source | 19 lacked the version in returned results, nine had the version without the literal and four included the literal but did not cite the required source | Two strict gains, three source-only recoveries, 14 unavailable and 13 still answered without the required source |
| 11 cited source without literal | Ten lacked the literal in the returned source pool, one omitted a returned literal | All 11 still failed the literal test |
| Seven form-only misses | Source and claim originally passed | Five fully recovered, 02 and 45 became unavailable |
| Eight other statuses | See below | No full recoveries |

Final grounding failures total 54. Two are out of scope, 13 lack the version in the returned pool, 23 do not cite a returned version (11 of those pools contain the literal), and 16 cite the version without the literal (four pools contain it). The 14 answered or partially answered cases without the required source are 03, 05, 20, 26, 28, 33, 34, 38, 44, 47, 49, 52, 58 and 59. They remain unsupported by this evaluator.

### Eight original status misses

| ID | Observation and disposition |
|---|---|
| 03 | MHT-CET brochure version returned without literal. Partial response now cites the wrong support. Reject. |
| 12 | Combined UG/PG brochure, partially verified version without literal. Remains unavailable. |
| 21 | Hospitality brochure literal returned. Scope screening leaves no applicable answer. No inference of engineering eligibility. |
| 30 | MBA/MMS brochure literal present, no eligible block selected. Remains unavailable. |
| 37 | Multi-programme brochure version present without literal. Remains unavailable. |
| 40 | Generic centre activities wording routed out of scope before supporting retrieval. Needs a clearer institutional identity. |
| 43 | Generic information brochure title. Agriculture version now present with literal, no applicable answer selected. |
| 68 | A generic link label supplies no identifying NIRF title. Still out of scope. Ask for the report name before relying on it. |

### Separate bounded diagnostic

[Conditional passage probe](../../benchmarks/phase7-stage4/probe.json) used only versions already cited on source-matched cases. It read up to 64 active passages per version via the existing restricted reader and ranked by question, section and body terms. It used the literal only after selection. One shared chunk in 54 had two versions and was excluded. The 31 remaining pools all contained the literal. The probe preserved 15/16 literal successes, lost 60 and recovered 0/15 misses. All 15 missed literals were absent from the question text. The generator sometimes uses a fragment from the archived body when the section label is absent there. A title request may not identify that fragment uniquely. More candidates alone did not solve selection.

The manual_review column flags possible paraphrases or unrelated excerpts on every source-matched literal failure, with the strict result preserved alongside. Inspect the exact local version and claim independently. No semantic verdict was assigned. No verification or privacy decision was overridden.

## Regression and timing

| Check | Result |
|---|---|
| Phase 2 | 30/30 retrieval, 13/13 exact |
| Phase 3 | 154/154 opening to 152/154 on both variants. institutional-11 and institutional-12 missed the innovation council source. |
| Phase 4 | 140/140, held-out 70/70, all seven forms 10/10 each, citations 220/220, numbers 35/35, safety 21/21, year 77/77, consistency 20/20, taxonomy 47/47 |
| Stage 4 fee, conflict-related context and instruction replay | 18/18 focused turns. Separate conflict, stale and inactive controls included in backend tests. |
| Exposed components | Citation reference and source boundary checks passed on 210/210 answer calls including abstentions. Exact numerical checks 91/91. No service-unavailable outcomes. |
| Tests | 14 private controls, 110 relevant backend tests, 10 frontend tests passed. 30 backend tests deselected, one Starlette deprecation warning. Live browser passed welcome, chat availability and health on the unchanged public route. |
| Database | Protected core fingerprints matched. 246 facts, 19,355 chunks and vectors each, six reviewed documentary facts. PostgreSQL timeout 2 s per statement. |

| Inclusive P95 in ms | Control | First | Section-aware |
|---|---:|---:|---:|
| Search across 210 answers | 3529.56 | 3524.40 | 4078.69 |
| Service across 210 answers | 3542.77 | 3552.45 | 4124.01 |
| Grounding search | 6633.18 | 7738.76 | 7128.85 |
| Grounding service | 6681.97 | 7796.85 | 7163.95 |

Search sums knowledge calls, including setup where present. Service measures the target answer without setup or HTTP transport. A turn can issue several bounded statements. Protected checks or test activity overlapped portions of the private runs. These are observed timings, not isolated causal estimates. Both candidates exceed the two-second retrieval goal. No new five-user qualification claimed.

## Trace and reproduction notes

Run from the repository root with the existing environment, PYTHONPATH including backend and benchmarks/phase7-stage4, and the read-only knowledge connection on loopback. Use a fresh results directory or separate checkout with the same local fixtures. Output creation refuses overwrite.

    python benchmarks/phase7-stage4/replay.py control
    python benchmarks/phase7-stage4/replay.py trial
    python benchmarks/phase7-stage4/replay.py section
    python benchmarks/phase7-stage4/guard.py trial
    python benchmarks/phase7-stage4/guard.py section
    python benchmarks/phase7-stage4/compare.py
    python benchmarks/phase7-stage4/probe.py
    python -m pytest benchmarks/phase7-stage4/test_candidate.py
    python -m pytest -m "not integration" tests/test_stage4.py tests/test_chat.py tests/test_multilingual.py tests/test_published_guidance.py tests/test_api.py
    npm.cmd test
    node tests/browser-smoke.mjs

Run the backend test command from backend and frontend commands from frontend. Trace JSONL files link the local question ID to observed intents, standalone parsed slot names, retained state keys, returned version hashes, expected version, original block hashes, citation handles, status and unchanged checks. Intent-only probes bypass answer generation. Claim hashes identify rendered blocks or original excerpts, not an independent semantic entailment score. The control collector initially hashed an absent citation version field. Ignore that constant placeholder. The CSV reconstructs possible control versions from active evidence ID mappings intersected with the observed pool. Subsequent traces join by ID and URL. The observed pool is after retrieval screening. A missing version there cannot be attributed specifically to initial discovery, privacy or indexing. Exact sub-filter decisions were not independently logged. No raw questions, private passages or credentials are in the trace outputs.

## Separate Stage 3 blockers

Engineering document Recall@30 66/70 versus 67, original and older Hindi document Hit@5 each 8/10 versus 9, exposed P95 2.401 s, five-user P95 2.460 and 2.408 s versus under 2 s. C092 remains 135/136. Newer-source packaging and passage Hit@5 each 12/14 are exposed development diagnostics on UNVERIFIED parents. Independent transfer, eligibility verification and human adjudication remain pending. No Stage 5 or deployment.

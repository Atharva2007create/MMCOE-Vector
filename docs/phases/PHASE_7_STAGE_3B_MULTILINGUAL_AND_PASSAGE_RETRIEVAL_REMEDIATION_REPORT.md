# Phase 7 Stage 3B — Multilingual and passage retrieval remediation

## Opening checkpoint and evidence

Stage 3B started on `8f6fb23460f2f891ca1df697a4edc947fee06459`. Local `master` matched GitHub and all four opening jobs passed. The live application was ready and reported deterministic generation. The retained PostgreSQL statement limit was two seconds. Stage 3B generated no new corpus embeddings and used no hosted inference. [Opening CI](https://github.com/Atharva2007create/MMCOE-Vector/actions/runs/50476396798) · [Stage 3 evidence](PHASE_7_STAGE_3_DOCUMENT_AND_PASSAGE_RETRIEVAL_REPORT.md)

The prior documentary candidate found **67/70** at Hit@5, but recovered **15/70** supporting passages at Hit@5 and **19/70** within the package. The public route scored **204/350**, with exact numbers at **91/91**. Stage 3’s original engineering set remains a development fixture, and the independent final Phase 7 dataset stays sealed.

## Supporting-passage loss audit

The audit reran the retained candidate with diagnostic instrumentation for its six-version selection, parent cutoff, child inclusion and package rank. The oracle tested archive coverage separately. Gold version or chunk identifiers are used only by the scorer.

| First observed loss point | 70 exposed grounding cases | 20 previously tested native cases |
| --- | ---: | ---: |
| Verified support absent from safe active archive | 9 | 0 |
| Expected version absent from candidate documents | 1 | 6 |
| Expected version outside selected documents | 3 | 3 |
| Parent chunk outside shortlist | 9 | 2 |
| Child failed the literal overlap requirement | 23 | 0 |
| Child outside the 24-item package | 6 | 2 |
| Child in the package below position five | 4 | 4 |
| Child retrieved in the first five | 15 | 3 |

The literal overlap requirement accounted for more losses than the parent cutoff. An expected detail can exist under a matching section with few shared body terms. A strict literal label sometimes describes a detail that the locator question did not expressly request. The original scores still include those cases. Eight internship document labels remain subject to personal-record restrictions. Stage 3B left the protections and archived records in place.

## Interpretation and passage experiments

The structured representation retains the original wording, canonical search form, relevant concepts and requested relationships, explicit and inferred admission fields, negation and academic-year identifiers. Reusable Hindi, Marathi and Roman terms connect established admissions concepts to the archive terminology. The public language and answer pipeline stays on the established route. The local E5 experiment uses the already-pinned embeddings and encoder.

The repaired passage profile selects parent rows within applicable versions, adds section relevance, and ranks child text independently from document rank. It keeps bounded overlapping windows inside each original prose chunk and keeps a table row intact. An overlapping word contributes to relevance while its absence alone no longer discards a safe span. The package carries original archived text, document and version identity, chunk or row identity, source URL, section and page or table coordinates. Unknown applicability is recorded as unresolved, and retrieved candidates remain subject to downstream factual verification.

FRA has 23 active archive versions with no full-text chunks. Twelve official reports link to already-verified fee table rows. The experimental documentary path reads those original cells with the evidence version and table coordinates. It needs no new ingestion. An explicit official-source probe returned the 2026–27 M.Tech report at table 1, row 9. The existing structured lookup remains responsible for exact numerical answers.

| Same 28 exposed grounding cases | Supporting Hit@5 | Package recall | Median / P95 |
| --- | ---: | ---: | ---: |
| Interpretation alone | 7/28 | 9/28 | 0.66 s / 1.25 s |
| Passage repair alone | 12/28 | 16/28 | 0.77 s / 1.39 s |
| Combined interpretation and passage repair | 12/28 | 16/28 | 0.63 s / 0.96 s |
| Combined with local dense parent lane | 12/28 | 16/28 | 0.72 s / 1.16 s |

Combined interpretation and passage repair matched the prior **57/70 Hit@1**, **64/70 Hit@3**, **67/70 Hit@5** and **70/70 Recall@30** for documentary candidates. The full exposed grounding cohort improved from **15/70 to 22/70** in the first five and from **19/70 to 32/70** in the package. The first-five result remained below the older Stage 2 passage score of **27/70**. Its documentary median/P95 was **0.69 s / 1.02 s**. Scope controls were **20/20**.

On the 20 exposed native cases, interpretation alone improved document Hit@5 from **11/20 to 19/20**. The combined pilot improved supporting Hit@5 from **3/20 to 13/20**. After the FRA documentary lane was added, the strict old set scored **17/20** for documents and **13/20** for passages. Two old labels expect a college-hosted source and the new explicit FRA path selected regulator-hosted reports. The strict labels were preserved. The dense experiment matched the lexical combined result on the exposed pilot passage measures and used more client CPU. No new encoder or hosted interpretation was selected.

## Concurrency and resource observations

The opening five-user workload reproduced `grounding-37`. SQL instrumentation identified the metadata passage ranking statement and captured `57014`. The isolated query plan scored 2,498 selected evidence rows, read 16,777 shared blocks and had 2,498 primary-key lookups. Connection-pool peak reached five and checkouts returned to zero. The failing transaction had a reduced remaining retrieval deadline, and the server returned its cancellation to the existing recovery layer.

The metadata SQL separates document selection and passage ranking. It scores up to 256 rows per statement, merges per-document winners with the original PostgreSQL tie-breaking, and keeps the Stage 2 statement limit. Eight paired archive probes returned identical ordered IDs. Quiet total latency for `grounding-37` was 647 ms before and 759 ms after batching. The added round trips trade single-statement tail latency for a higher total in that isolated sample. The initial five-user verification after batching passed **19/19**, with a **23.03 s** P95 and zero cancellations.

The owner provided three point-in-time Docker readings during Stage 3B. PostgreSQL measured 54.37% to 87.86% CPU and 200.0 to 202.3 MiB. Backend measured 8.60% to 67.04% CPU and 164.8 to 178.3 MiB. Frontend measured 0.00% to 0.01% CPU and 323.4 MiB. The displayed allocation was 7.382 GiB. These observations show active database CPU with memory well below the allocation. They are snapshots and cannot establish a sustained peak or a before-and-after memory delta.

## New engineering fixture

The fixture was verified against retained archive versions and safe supporting passages or exact FRA table rows before scoring. It includes 35 document or claim families with two differently worded prompts each, ten prompts per form. All five authorities are represented. MMCOE has 24 prompts, CET Cell 12, NTA 12, MahaDBT 12 and FRA 10. The fixture is an engineering confirmation. Its prepared file SHA-256 is `e8f19c8c6b7c8fc93b26a12919dbcedb6f2c7ad1f4faf2553b671ffa3d591a2c`.

## Legacy passage comparison and selected candidate

The full legacy hybrid lane combined three initial legacy chunks with two Stage 3B passages before filling the wider package. It reached **30/70** at passage Hit@5 and **35/70** package recall. It failed five retrieval calls and reached **2.85 s median / 4.90 s P95** on the exposed grounding group. It was rejected for runtime reliability.

The narrower catalogue-only lane retained the document rank, restored Stage 2 passage Hit@5 to **27/70**, and improved package recall to **36/70**. It completed the 70 exposed development cases with no service failures at **1.27 s median / 2.49 s P95**. It matched the older precision result without exceeding it. The existing exposed documentary Hit@5 remained **67/70** because this lane only changes passage selection. It offered sufficient development improvement to run one frozen engineering confirmation, with promotion still contingent on accuracy and reliability.

## Frozen first attempt

The selected catalogue-only candidate was locked at implementation commit `02b0eba74c968486162ec89f4bdc4c932d484ce1`. The fixture hash above was verified before execution. This is the first attempt. The 70 questions are from new families and use a different source distribution from Stage 3’s earlier 70-question set. The result is therefore a separate qualification against the same thresholds.

| Gate | Required | Observed | Result |
| --- | ---: | ---: | --- |
| Document Recall@30 | 67/70 | 58/70 | Miss |
| Document Hit@5 | 63/70 | 49/70 | Miss |
| Supporting passage within 24 | 67/70 | 43/70 | Miss |
| Supporting passage Hit@5 | 63/70 | 36/70 | Miss |
| Document Hit@1 and Hit@3 | Descriptive | 37/70 and 47/70 | Measured |

| Form | Document Hit@5 | Passage Hit@5 |
| --- | ---: | ---: |
| English | 6/10 | 5/10 |
| Native Hindi | 5/10 | 3/10 |
| Native Marathi | 5/10 | 3/10 |
| Roman Hindi | 7/10 | 7/10 |
| Roman Marathi | 8/10 | 4/10 |
| Mixed English–Hindi | 10/10 | 7/10 |
| Mixed English–Marathi | 8/10 | 7/10 |

| Authority | Document Recall@30 | Document Hit@5 | Passage in package | Passage Hit@5 |
| --- | ---: | ---: | ---: | ---: |
| MMCOE | 17/24 | 15/24 | 14/24 | 13/24 |
| Maharashtra CET Cell | 10/12 | 9/12 | 6/12 | 4/12 |
| MahaDBT | 9/12 | 5/12 | 4/12 | 2/12 |
| Maharashtra FRA | 10/10 | 10/10 | 10/10 | 10/10 |
| NTA JEE | 12/12 | 10/12 | 9/12 | 7/12 |

The first attempt had 67 available packages, three no-match outcomes, zero service failures and zero passages flagged by the disclosure checker. Candidate median was **0.66 s** and P95 **1.11 s** for this question mix. MahaDBT and native-language prompts remained the largest deficits. Generic source labels such as SchemeData provide little discrimination among schemes. Criterion-level evidence still falls below title-level discovery for both Maharashtra CET Cell and NTA, where relevant rules can be several sections away from the title. The targeted terminology gains on previously exposed native prompts were insufficient on the broader set. The official FRA table lane demonstrated that exact, applicable source rows can be recovered without a new corpus or new embeddings. Of the 34 passage Hit@5 misses, 12 had no correct document in the shortlist and 15 found the document but never collected the supporting passage. Seven had the passage available below position five.

## Final reliability decision

The three sequential runs and the one- and three-user runs passed **19/19** each with zero cancellations. The five-user full-suite attempt passed **16/19**. Three operations, for `grounding-12`, `grounding-30` and `grounding-37`, hit their cumulative retrieval deadline. Its P95 was **39.77 s**. Two separate five-user samples passed **19/19** with P95 values of **23.03 s** and **26.42 s**. The failed full-suite attempt lies between those observations. Both successful samples returned all pooled connections. The zero-cancellation and repeated concurrency gates remain open.

A separate one-statement optimization short-circuited zero-rank terms and changed how inactive chunks were excluded. Four paired probes preserved exactly the same ranked IDs and all were slower. The Stage 3B batching experiment was therefore removed from the default call path. The current public retrieval module matches the verified Stage 3 commit byte for byte. The experiments are retained for reproduction. The two-second PostgreSQL limit remains unchanged.

## Protected functionality and application status

The targeted PostgreSQL archive checks passed **30/30** for Phase 2 retrieval and **13/13** for exact structured lookup. Both new query and passage unit tests and the controlled rollback and disconnect recovery test passed. The selected candidate's scope and availability controls passed 20/20. The final backend suite passed 309/309 including archive and integration checks, with the existing Starlette test-client warning. All ten frontend tests and the live Chromium smoke passed. The opening and closing fingerprints match, covering 246 original structured facts, six reviewed documentary facts, 19,355 chunks and 19,355 vectors, as well as their existing source and document provenance.

The experimental candidate is outside the public application. The most recent full public 350-case result remains the verified Stage 3 **204/350** with **91/91 exact numerical checks**. A new integrated run requires a qualified candidate. No per-case grade from the earlier public run was replaced. The protected exact numerical, conversation, clarification and safety route keeps the previous implementation. C092 remains documented separately.

| Acceptance group | State |
| --- | --- |
| Exposed document Hit@5 | Candidate retained 67/70 |
| Exposed passage precision and recall | Hit@5 recovered to 27/70 and package recall improved to 36/70 |
| Four fresh engineering thresholds | Open |
| Seven per-form document thresholds | Open. One form passed |
| Retry recovery and source/privacy controls | Verified on the targeted suites |
| Repeated execution and concurrency | Open |
| Corpus and provenance | Verified intact |
| Candidate promotion and new integrated 350-case result | Pending a qualified candidate |
| GitHub | Verify the evidence commit and its four jobs before treating it as synchronized |

Stage 3B remains incomplete. The next architecture decision is whether to build a small derived index of verified section and passage representations for native-language queries. The comparison must prove improvement on section-level evidence and eligibility conditions, while preserving a two-second retrieval target and avoiding the expensive dual full-search fallback. A new frozen set will be needed before any later promotion. Stage 4 claim-level generation and verification remain deferred. The original independent and human-review gates remain in place.

[Benchmarks and reproduction instructions](../../benchmarks/phase7-stage3b/README.md) · [Machine-readable scorecard](../../benchmarks/phase7-stage3b/results.json)

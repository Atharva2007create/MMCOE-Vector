# Phase 7 Stage 3 — Document and passage retrieval

**Stage 3 remains incomplete.** The candidate improves exposed document discovery, but misses the frozen document and passage thresholds. Keep the Stage 2 public route as the operational baseline.

## Opening and scope

The clean opening checkpoint was `655a9bf2d9386077f1d1c966f80fb9256f033095` on `master`. Ingestion, frontend, backend and Compose all passed for that commit. The live API reported deterministic generation. PostgreSQL was 17.12 with pgvector 0.8.7, Alembic head `0005_documentary_facts` and a two-second statement timeout. Docker Desktop denied the agent access to its engine pipe. The application and archive were independently reachable over localhost. [Stage 2 CI](https://github.com/Atharva2007create/MMCOE-Vector/actions/runs/50472170326) · [Stage 2 report](PHASE_7_STAGE_2_POSTGRESQL_AND_RETRIEVAL_EXECUTION_RELIABILITY_REPORT.md)

Stage 2 had closed at 204/350 overall, 57/70 documentary Hit@5, 91/91 exact numbers and zero infrastructure errors in 470 operations. Stage 3 used US$0 in inference. The frontend, public API, existing E5 and private GPT-OSS integration kept their Stage 2 behavior.

## Findings from the frozen exposed development cases

The original application returned ranked chunks. Several documents can share a title, and many returned chunks can come from one document. Some explicit locator responses resolved through existing answer logic and had no production hybrid rank. The opening 30-passage diagnostic is a measure of how often the version was discoverable within 30 returned chunks. It does not measure recall from a list of 30 distinct versions.

The archive contains 683 active, non-withheld versions. Of those, 196 have no active searchable passage, 261 have an assigned academic year, 326 have a searchable section heading, and zero have a populated version publication-date field in this catalogue snapshot. Seventy exact title strings repeat across active versions. Sixty-five of the 140 audited labels share an exact title. Visible URLs and case sources distinguish several otherwise indistinguishable titles. The audit did not treat dates embedded in URL paths as publication dates and made no corpus repairs based on titles alone.

| Observed mechanism | Cases across 140 |
| --- | ---: |
| Verified by the controlled read | 68 |
| Available in the wider control despite the production top-five miss | 11 |
| Version outside the control top five, but present in the wide result | 14 |
| Eligible version absent from the wide result | 3 |
| Version with no safe, active searchable passages | 8 |
| Correct version in control top five but literal supporting passage absent | 24 |
| Literal recovered by control while downstream strict claim check failed | 10 |
| Literal marker could not be verified in safe active text | 2 |

The last two rows need separate interpretation. A wider control can recover evidence the original production response never saw. It does not prove the renderer discarded that evidence. For the two unverified literal labels the available archive does not substantiate the expected substring, which could reflect extraction, wording or labelling. The audit did not assign a definitive label inconsistency without corroboration.

A targeted archive check found the retained extraction for all eight versions with no safe active passages. All 83 retained chunks inspected in these eight internship versions triggered the existing personal-record disclosure filter. The two unverified literal cases also have retained extractions, with one and 25 safe active chunks respectively. The expected markers were unavailable in that safe text. Stage 3 preserved the original records, disclosure rules and provenance. No new extraction or embedding was needed for this audit.

The oracle supplied the expected version only to the diagnostic. It found a verifiable literal marker in 61/70 grounding cases. The wide opening control returned 30/70 in its first 30 passages and 27/70 in its first five. Several exposed prompts provide a title or section while their literal expectation describes a specific unseen detail. Those questions demonstrate passage coverage limits and are weak evidence of answer-grounding correctness by themselves.

## Candidate architecture and exposed comparison

The isolated candidate ranks official versions using normalized title and URL, retrievable headings, inverse catalogue frequency, coherent adjacent terms and exact-title evidence. The original message remains available beside its canonical representation. Controlled normalization adds general technical and admissions terms in Hindi, Marathi and Roman forms. Active, withheld, source, year, historical-version, category and other explicit filters flow through existing verified database predicates. Structured requests, live inventory and personal commitments follow existing boundaries.

Within the six highest-ranked versions with content, the candidate reads at most eight parent chunks per version in groups of three, retains page, table, row and section identifiers, and ranks bounded child passages using original text. It returns at most 24 passages. Scope eligibility is separate from relevance. A candidate can be marked conflicting, and no candidate establishes an answer on its own. The package is an internal experimental entry point. It has no public routing change.

| Exposed measure | Stage 2 baseline | Stage 3 candidate |
| --- | ---: | ---: |
| Documentary Hit@1 / Hit@3 / Hit@5 | 33/70 · 50/70 · 57/70 | 57/70 · 64/70 · 67/70 |
| Documentary MRR@10 | 0.6014 | 0.8752 |
| Exact expected version discovered in the bounded wide baseline or top-30 candidate versions | 68/70 | 70/70 |
| Grounding document Hit@5 | 48/70 | 64/70 |
| Literal supporting passage in first 5 | 27/70 in the opening wide control | 15/70 |
| Literal supporting passage by position 24 | 30/70 in the opening wide control | 19/70 |
| Documentary diagnostic median / P95 | 1.46 s / 2.83 s | 0.68 s / 1.25 s |

The document gate is met in the controlled candidate comparison. The existing production scorer remains on the previous route. The passage regression prevents promotion. Increasing the document score alone does not recover a requested claim. Stage 7I had already measured poor returns and excessive latency from the MiniLM cross-encoder. Stage 3 added no reranker or model dependency.

## Frozen engineering confirmation

The unchanged fixture was frozen at SHA-256 `bac5b4302c6da5572658d223cbbe5f96b4f036e080a790d3011b33ba174bb48c`. It contains 70 prompts, ten in each form, covering ten source and claim families distinct from the exact version labels used in the exposed development benchmark. Each family is paraphrased across forms and each source/version/anchor was verified in the archive before execution. This is engineering confirmation authored by the implementation agent. All ten reference versions are MMCOE-hosted. Generalization across all five source authorities remains unverified by this fixture. The selected candidate commit was `8dc751c91748c9c9dabee6b8d6c549db99953544`.

| Gate | Target | Observed | Result |
| --- | ---: | ---: | --- |
| Document Recall@30 | 67/70 | 64/70 | Miss |
| Document Hit@5 | 63/70 | 60/70 | Miss |
| Literal supporting passage in the package | 67/70 | 55/70 | Miss |
| Literal supporting passage Hit@5 | 63/70 | 39/70 | Miss |
| Documentary Hit@1 / Hit@3 | Descriptive | 47/70 · 57/70 | Measured |
| Unexpected service errors / cancellations | Zero | Zero | Pass |

| Input form | Document Hit@5 | Supporting-passage Hit@5 |
| --- | ---: | ---: |
| English | 10/10 | 9/10 |
| Native Hindi | 6/10 | 1/10 |
| Native Marathi | 5/10 | 2/10 |
| Roman Hindi | 10/10 | 7/10 |
| Roman Marathi | 9/10 | 5/10 |
| Mixed English–Hindi | 10/10 | 8/10 |
| Mixed English–Marathi | 10/10 | 7/10 |

Native Hindi and Marathi missed the required 9/10 documentary threshold. Nine of the ten document Hit@5 misses share zero normalized terms with their expected title and URL. Examples include fully translated postgraduate power electronics, employer feedback, and the regulated fee schedule. A small terminology dictionary preserves common domain words but provides inadequate cross-language coverage when the question translates the whole label. Fresh candidate latency was 0.58 s median and 0.94 s P95. No set member was rerun for a better grade.

The 20 scope and availability controls passed. Five required live or unpublished confirmation, five asked for future-year evidence, five used incompatible or unavailable scopes, three exercised ambiguous documentary candidate responses, and two verified routing to structured lookup. These checks measured applicability, availability and routing. They did not independently establish claim entailment or exhaustive conflict resolution.

The candidate confirmation ran once the implementation and fixture were locked, ahead of the longer unchanged public-route regression runs. Its gates remain failed. The 350-case fresh independent Phase 7 confirmation was reserved and was not evaluated in Stage 3.

## Original-language E5 and passage expansion ablation

The first four exposed cases per input form and component supplied 56 pairs. The additional original-language E5 candidate lane preserved document Hit@5 at 25/28 for locator and 25/28 for grounding. Grounding passage Hit@5 remained 7/28, and package recall remained 9/28 with or without same-parent neighboring context. Native Hindi stayed at 8/8 and native Marathi at 7/8 for this deliberately exposed subset. This small sample gave no quality lift and added a database/model lane. The combined median was 0.87 s and P95 was 1.38 s. The ablation was not selected and the frozen set was not repeated.

## Exposed production regression and execution

The unchanged public route reran all 350 exposed cases. The score remained 204/350. All 350 individual grades stayed the same, with zero improved and zero regressed. The former validation partition stayed at 76/141. Component scores were intent 67/70, parameters 45/70, documents 23/70, grounding 12/70, and behaviour 57/70. Documentary Hit@5 remained 57/70. Required source scoring was 156/231, literal claim support 19/70, exact parameters 86/91, exact numerical checks 91/91 and citation references 280/280. The scorecard records results for every input form, knowledge domain and query category.

All 330 normal retrieval operations completed. Median and P95 rose from 722 ms and 1,540 ms to 782 ms and 2,033 ms. The P95 was about 32% above the earlier run and slightly over the proposed two-second Stage 3 budget. Five of 140 wide diagnostic calls returned PostgreSQL statement cancellations with SQLSTATE `57014`. There were zero user-visible service errors. These are first-attempt measurements on the retained production route. The isolated Stage 3 candidate was outside that path. The five original diagnostic failures remain in the scorecard regardless of replay outcome.

## Protected verification and integrity

| Control | Observed result |
| --- | --- |
| Phase 2 retrieval and structured checks | 30/30 and 13/13 |
| Phase 3 deterministic | 154/154 |
| Phase 4 multilingual and held-out | 140/140 and 70/70 |
| Phase 4 numerical, citations and consistency | 35/35, 220/220 and 20/20 |
| Focused Phase 7 | 135/136, with C092 retained |
| Focused numerical, context, clarification, safety and uncertainty | 70/70, 15/15, 10/10 and 24/24 |
| Backend including archive and controlled cancellation and disconnect | 307/307, one existing test-client deprecation warning |
| Frontend and live Chromium smoke | 10/10 and passed |

The Stage 2 reliability suite passed 19/19 in each of three sequential runs and at one and three users. The five-user first attempt passed 18/19. One `grounding-37` retrieval operation returned a PostgreSQL `57014` cancellation around 2.04 seconds. Five-user first-attempt P95 was 27.08 seconds compared with 23.58 seconds in Stage 2. Pool peak was five, with zero checkouts after the run. The controlled rollback and reconnect test passed in the disposable integration database.

The database hash comparison matched at opening and closing for 246 original facts, six documentary facts, 19,355 original chunks, 19,355 original vectors and the pinned multilingual E5 configuration. Document, resource, version and evidence-link fingerprints also matched. The PostgreSQL postmaster start time was unchanged and there were zero sessions idle in a transaction. No archive text or embedding was replaced.

All five first-attempt wide diagnostic failures recovered in isolated replay. The replay leaves the original counts intact. The separate five-user replay again passed 18/19, with one PostgreSQL cancellation on `grounding-37` and a P95 of 23.99 seconds. This reproduces a concurrency-sensitive timeout on the retained route and keeps the execution gate open. The two-second limit stayed in place.

## Stage 3 acceptance and handover

| Gate | Status |
| --- | --- |
| Failure decomposition and catalogue audit | Completed |
| Existing documentary Hit@5 target | The isolated candidate reached 67/70. Production remains 57/70 because the candidate failed promotion gates |
| Frozen document and passage retrieval | Open. All four headline thresholds missed |
| Cross-language generalization | Open. Native Hindi and Marathi missed the per-form threshold |
| Scope, availability and protected accuracy | 20/20 boundary checks. Protected scores retained |
| Execution reliability | Open. Five wide cancellations in the first exposed run. One cancellation in each five-user run |
| Corpus and provenance integrity | Passed |
| GitHub verification | The Stage 2 opening commit passed all four jobs. Verify the final Stage 3 evidence commit in its workflow run |

Keep the candidate separate from the public route. The remaining retrieval work is reliable native-language mapping to official labels, followed by within-version passage ranking that matches the requested relationship, exception or number. The original-language E5 and neighboring-text ablation supplies a rejection control. Use new frozen queries for any future qualification. The previous 70 answers are now exposed. Carry forward the candidate's source IDs, original text, section and table coordinates and conservative applicability states as inputs for claim verification when authorized. Independent human review and the remaining original Phase 7 thresholds stay pending. Stage 4 has not started.

[First-attempt scorecard and replays](../../benchmarks/phase7-stage3/results.json) · [Reproduction instructions](../../benchmarks/phase7-stage3/README.md) · [GitHub Actions](https://github.com/Atharva2007create/MMCOE-Vector/actions?query=branch%3Amaster)

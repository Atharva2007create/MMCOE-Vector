# Phase 7 Stage 3C — Context-enriched multilingual passage retrieval

## Opening checkpoint

Local `master` and remote `master` matched at `7dd431a77ec7991227aa64847b52891168fb8bd9`, with a clean working tree. Backend, frontend, ingestion and Compose passed at that revision. The live backend returned ready with PostgreSQL available. The archive reported PostgreSQL 17.12, pgvector 0.8.7, migration `0005_documentary_facts` and a two-second statement timeout. All opening source, record, chunk and vector fingerprints matched the recorded Stage 3B closure. [Opening GitHub Actions run](https://github.com/Atharva2007create/MMCOE-Vector/actions/runs/50759912003)

## Why the previous architecture missed evidence

Stage 3B’s 34 fresh passage misses break down into 12 cases with the document absent, 15 with the right document and no supporting span in the package, and seven with the supporting span below fifth. Both native input forms scored 3/10 passage Hit@5. The English result of 5/10 shows that the underlying issue extends beyond language normalization. A generic title such as `SchemeData` can hide the relevant source before passage ranking starts. Title-first discovery and per-document parent caps discard actionable passages that an improved final ranker cannot recover. The legacy fallback also does extra SQL work, and batching changed individual statement cancellations into cumulative deadlines in one of the five-user runs. [Stage 3](PHASE_7_STAGE_3_DOCUMENT_AND_PASSAGE_RETRIEVAL_REPORT.md) · [Stage 3B](PHASE_7_STAGE_3B_MULTILINGUAL_AND_PASSAGE_RETRIEVAL_REMEDIATION_REPORT.md) · [Stage 2](PHASE_7_STAGE_2_POSTGRESQL_AND_RETRIEVAL_EXECUTION_RELIABILITY_REPORT.md)

## Pilot representation and corpus

The shared cohort includes 4,388 original evidence parents from 476 versions and 12 FRA versions supported by verified rows. Selection sampled across the retained sections and coordinates using fixed per-version caps. Selection ran before loading expected labels and did not use a question or a gold version to choose a record. Recorded exclusions include 349 privacy-screened or blank entries, 958 duplicated parents within the same version and 1,002 repetitive navigation entries. The remaining corpus includes 872 CET Cell parents, 1,530 MahaDBT, 1,758 MMCOE and 228 NTA. FRA has no comparable body chunks and uses the same production-independent exact-row path in all variants. The cohort uses 7,610 derived units. The 42 development questions cover seven input forms and 31 families. Eight prior questions had no complete labelled span in the fixed cohort. They were documented before scoring and excluded from question selection. The same 42 cases and eligible sources apply to all variants. [Frozen fixture and reconstruction](../../benchmarks/phase7-stage3c/README.md)

The frozen question and label file has SHA-256 `cbdb8c7602458da2f81b44daaa9218702266182a39349286a2f161434a16d780`. The corpus representation fingerprint is `c34414f384f3d718d426d9f87e492de2c30255538d7f8ea5c00de832771e910f`. Benchmark code and scope are recorded at `f47c9ca08230bd80902f89cab487573cbf733b3c`.

The continuation reopened on the same `f47c9ca` at local and remote `master`. All four GitHub Actions jobs passed for that checkpoint. The offline E5-base process had stopped with 6,816 of 7,610 vectors checkpointed. The completed prefix matched the frozen model, corpus and matrix shape, and every saved vector was finite and unit-normalized. The resumed process encoded the remaining 794 units. [Pilot checkpoint CI](https://github.com/Atharva2007create/MMCOE-Vector/actions/runs/50837079303)

Derived units preserve entire table rows and overlap long prose windows within the original archived chunk. Each span resolves through its original chunk ID, version, URL and available section, page, table and row coordinates. Original span text is kept apart from searchable context. The searchable text uses recorded authority, descriptive title, academic year, examination year, section and an unambiguous archived MahaDBT scheme heading where available. Thirteen verified in-version scheme headings were usable. The archived section, title and body also retain explicit programme, department and route wording where present. Fields absent from the archive stay unknown. The experiment does not infer headers across different rows or combine clauses from separate archived chunks.

Full parent text, headings and titles go through the existing archived-disclosure guard before representation or embedding. A child span is checked before indexing and the source text is rechecked on resolution. Inactive and withheld versions are excluded in the read-only extraction. The experimental matrix is pinned to the content and evidence manifest generated from the current eligibility snapshot. A changed manifest makes the existing matrix ineligible for reuse. This is an offline experiment and has no live index invalidation service.

## Comparisons and model selection

| Variant | Documentary retrieval |
| --- | --- |
| A | Stage 3B `catalogue_fallback` with the archive evidence IDs and catalogue restricted to the shared cohort |
| B | Direct passage search on original parents using existing 384-dimensional E5-small vectors and original-body BM25 |
| C | Direct passage search on context-enriched archive spans using separately derived 384-dimensional E5-small vectors |
| D | Same spans, searchable context and fusion as C, with the independently pinned 768-dimensional E5-base model |

The direct variants use bounded lexical and cosine lanes, reciprocal-rank fusion, document discovery from the highest-ranked passages, and a 24-item evidence package. Exact official fee rows stay on the verified row path. The selected alternative uses the publisher’s MIT-licensed `intfloat/multilingual-e5-base` CPU ONNX int8 export at `d128750597153bb5987e10b1c3493a34e5a4502a`. Its published English Mr. TyDi MRR@10 is 58.5 versus 54.5 for E5-small, and the reported cross-language average is 65.9 versus 64.4. The model family supports the XLM-R language set. The pilot explicitly tests English, Hindi and Marathi, including Roman and mixed forms. Those Mr. TyDi summary figures do not establish performance on this project’s Hindi or Marathi queries. The two verified files total 295,769,071 bytes. Both encoders use local CPU execution, E5 query and passage prefixes, masked mean pooling and L2 normalization. [Publisher model card](https://huggingface.co/intfloat/multilingual-e5-base) · [Pinned CPU export](https://huggingface.co/intfloat/multilingual-e5-base/tree/d128750597153bb5987e10b1c3493a34e5a4502a/onnx)

## Prior scorecards

The exposed document and grounding cohorts each have 70 questions. Their metrics compare the established checkpoints on those same exposed tasks. The Stage 3 and Stage 3B engineering confirmations each used a different set of 70. The Stage 3C pilot selects 42 from the now-exposed Stage 3B engineering fixture and scores all variants on a shared, smaller corpus. These three sets support different comparisons.

| Checkpoint | Exposed document Hit@5 | Exposed passage Hit@5 / package | Fresh doc Recall@30 / Hit@5 | Fresh passage package / Hit@5 |
| --- | ---: | ---: | ---: | ---: |
| Stage 2 | 57/70 | 27/70 / 30/70 | — | — |
| Stage 3 | 67/70 | 15/70 / 19/70 | 64/70 / 60/70 | 55/70 / 39/70 |
| Stage 3B | 67/70 | 27/70 / 36/70 | 58/70 / 49/70 | 43/70 / 36/70 |

The last integrated public 350-case run measured 204/350 overall and 91/91 exact numerical checks. The documentary and grounding components were 23/70 and 12/70. Cohort-contained pilot scores have their own denominator and cannot replace those verified application scores.

## Targeted baseline verification

The unchanged application passed Phase 2 retrieval **30/30** and exact structured lookup **13/13** against the live retained archive. The four new experimental unit tests, the existing Stage 3B documentary tests and the knowledge tests passed **30/30** together. The archive-enabled published guidance suite passed **42/42**. Live Chromium reached the welcome screen, received real chat availability and passed the backend health assertion. The chat status endpoint reported deterministic generation. `pip check` and the experiment’s Ruff lint and formatting checks passed.

## What the E5-small pilot established

The raw direct search gained one document at depth 30 over A and lost four top-five documents and four top-five passages. That comparison isolates the consequences of replacing title-first discovery with the direct hybrid search recipe using the stored parent vectors. Context and shorter spans recovered four passage hits and five package hits over B. Compared with A, C gained three document hits at depth 30 and two supported packages, while top-five passage retrieval stayed at 28/42. Native Hindi passage Hit@5 was 3/6 and Roman Marathi 2/6. English reached 6/6.

Of C’s 14 passage misses, one was absent from the fused candidate pool, five were present in the pool and absent from the 24-result package, and eight were packaged below fifth. The 2024–25 CET institute-level extension date is a demonstrated packaging loss. Its supporting span reached raw fusion ranks 15 and 24 under two wordings, yet both packages selected another span from the same parent before reaching the literal date. The native Marathi NTA helpdesk label reached pool rank 156. The Roman Marathi MMCOE educational-objective label remained absent from the pool even though the literal support was verified when freezing the cohort. These cases identify separate failures in cross-language discovery, evidence ranking and the per-parent package limit.

## Completed embedding comparison

| Variant | Doc Hit@1 / Hit@3 / Hit@5 | Doc Recall@30 | Passage candidate recall | Passage in package | Passage Hit@5 | Median / P95 retrieval | Peak process memory |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A · Stage 3B control | 26 / 35 / 35 | 38/42 | Uninstrumented | 34/42 | 28/42 | 320 / 556 ms | 221 MiB |
| B · Stored E5-small | 19 / 26 / 31 | 39/42 | 37/42 | 31/42 | 24/42 | 237 / 336 ms | 679 MiB |
| C · Enriched E5-small | 30 / 31 / 34 | 41/42 | 41/42 | 36/42 | 28/42 | 193 / 259 ms | 1,041 MiB |
| D · Enriched E5-base | 23 / 25 / 28 | 39/42 | 39/42 | 31/42 | 22/42 | 232 / 333 ms | 1,256 MiB |

Scores share the 42 questions and the same eligible archive cohort. All 168 calls returned packages without retrieval service errors or disclosure flags. Variant C had the best candidate recall, package recall and P95 among the direct configurations. E5-base gained one MahaDBT top-five passage and one Roman Marathi passage over E5-small. It lost four MMCOE top-five passages and regressed on five of the seven input forms. Both encoders retained FRA exact rows at 8/8. The E5-small matrix was 11.15 MiB and required 21.5 minutes of indexing and 39.8 minutes of CPU time. E5-base was 22.29 MiB and required 68.5 minutes of indexing and 123.8 minutes of CPU time across both sessions. Peak process memory includes the cohort, model runtime and indexing or scoring workspace. The matrices and original model files remain in the local ignored directories. [Embedding scorecard and index manifests](../../benchmarks/phase7-stage3c/results.json)

## Passage selection and reranker ablations

The continuation recreated E5-small's fused pools once. All 42 baseline document ranks, supported passage ranks, candidate ranks and outcomes matched the prior checkpoint. The continuation then replayed the same pools. The first reconstruction attempt hit one two-second PostgreSQL timeout on the old bulk read of original vectors. The continuation already had the E5-small derived matrix, so its archive reader now skips that unused bulk read. The application and global statement timeout stayed at two seconds. The first attempt is recorded separately from the successful case runs.

The corrected selector treats each ranked window separately. It removes a repeated quote at the same provenance or a window covered by a selected window from the same parent. Distinct windows keep their original offsets, context and source. The two CET extension-date phrasings entered the package at ranks 15 and 24. The MahaDBT mandatory-field guide in native Hindi fell outside the 24-item package. The isolated change therefore recovered two of the five prior package omissions, lost one prior success and gained one net, from 36/42 to 37/42. Passage Hit@5 stayed at 28/42. The package contained zero identical quoted windows. Across 42 packages, 39 windows overlapped at least half of a previously selected same-parent span. Added median/P95 time was 1.04/1.75 ms.

The reranker scores query–passage relevance with the existing MIT-licensed multilingual E5-small model, lexical agreement with the original clause and verified title or heading, and signals for the requested field. Numeric date or deadline evidence can increase relevance when the passage also agrees with the question. Native and Roman-script forms go through the same method. The original interpretation and the canonical form were scored independently and together. Each request reuses the original query vector and cached passage vectors. The canonical modes need at most one extra ONNX query encoding on two CPU threads. There is no second model to load. The earlier multilingual MiniLM cross-encoder took 7.69 s median on 30 candidates after optimization, which ruled out repeating that configuration. [E5-small model card](https://huggingface.co/intfloat/multilingual-e5-small) · [Prior cross-encoder experiment](PHASE_7I_DOCUMENTARY_RAG_RECONSTRUCTION_REPORT.md)

| Fused prefix | 10 | 20 | 30 | 48 | 64 | 96 | 160 | Full pool |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Correct passages available | 30/42 | 35/42 | 38/42 | **40/42** | 40/42 | 40/42 | 41/42 | 41/42 |

Forty-eight was the smallest tested prefix with 40 supporting passages. Reranking reordered that prefix and kept the full tail. The exact FRA lane bypassed the reranker. The prefix coverage is a development diagnostic computed by the scorer. The selector and reranker receive no expected answer labels. Timings combine one measured baseline retrieval with separately measured pass costs on the same saved pool. This includes the original package construction, so it is a conservative replay estimate. Peak process memory for the reranking run was about 668 MiB.

| Continuation variant | Doc Recall@30 | Doc Hit@5 | Candidate recall | Passage in package | Passage Hit@5 | Median / P95 | Added median / P95 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A · E5-small replay | 41/42 | 34/42 | 41/42 | 36/42 | 28/42 | 239 / 309 ms | — |
| B · Window selection | 41/42 | 34/42 | 41/42 | 37/42 | 28/42 | 241 / 310 ms | 1 / 2 ms |
| C · Original query | 41/42 | 34/42 | 41/42 | 36/42 | 26/42 | 285 / 354 ms | 46 / 61 ms |
| C · Canonical query | 41/42 | 34/42 | 41/42 | 37/42 | 29/42 | 319 / 389 ms | 79 / 105 ms |
| C · Combined query | 41/42 | 34/42 | 41/42 | 36/42 | 29/42 | 320 / 389 ms | 79 / 107 ms |
| D · Canonical query and document ranking | 41/42 | **36/42** | 41/42 | **37/42** | **29/42** | 323 / 392 ms | 84 / 111 ms |
| Bounded overlap correction on D | 41/42 | 36/42 | 41/42 | 37/42 | 29/42 | 326 / 402 ms | 3 / 6 ms over D |

Canonical-query reranking recovered the Roman Hindi MahaDBT pop-up guidance and the native Marathi Pragati entry-year clause in the top five. Mixed Marathi innovation-council functions dropped below fifth. The native Hindi MahaDBT mandatory-field guide returned to the package, and the Roman Marathi NTA syllabus clause dropped out. Canonical mode is the strongest tested passage variant by first-five hits and package coverage. D promoted the native Marathi NTA helpdesk and Pragati documents into the first five without changing shortlist membership. Explicit document-location requests retained their previous title-based order. The bounded overlap correction combined evidence only inside the same archived parent when at least half the shorter span overlapped, with limits of 1,300 characters and 120 words. It reduced substantially overlapping selected windows from 33 to two without changing a grade. D retained the same scores at lower latency. [Continuation scorecard and case deltas](../../benchmarks/phase7-stage3c/continuation-results.json)

## Final pilot by language and authority

| Input form | Document Hit@5 | Candidate recall | Package recall | Passage Hit@5 |
| --- | ---: | ---: | ---: | ---: |
| English | 6/6 | 6/6 | 6/6 | 6/6 |
| Native Hindi | 4/6 | 6/6 | 5/6 | 3/6 |
| Native Marathi | 6/6 | 6/6 | 5/6 | 4/6 |
| Roman Hindi | 5/6 | 6/6 | 5/6 | 5/6 |
| Roman Marathi | 3/6 | 5/6 | 4/6 | 2/6 |
| Mixed English–Hindi | 6/6 | 6/6 | 6/6 | 5/6 |
| Mixed English–Marathi | 6/6 | 6/6 | 6/6 | 4/6 |

| Authority | Document Hit@5 | Candidate recall | Package recall | Passage Hit@5 |
| --- | ---: | ---: | ---: | ---: |
| MMCOE | 9/12 | 11/12 | 10/12 | 8/12 |
| Maharashtra CET Cell | 7/8 | 8/8 | 7/8 | 4/8 |
| MahaDBT | 6/7 | 7/7 | 7/7 | 5/7 |
| Maharashtra FRA | 8/8 | 8/8 | 8/8 | 8/8 |
| NTA JEE | 6/7 | 7/7 | 5/7 | 4/7 |

The best continuation configuration had 13 passage Hit@5 misses. Eight passages remained below fifth in the package. Four were present in the full pool but absent from the package, including the NTA helpdesk clause at pool rank 156. The Roman Marathi IT educational objective remained the single full-pool miss. Roman Marathi top-five document and passage results remained at 3/6 and 2/6 in all three query representations. These observations show two distinct problems. Most recoverable passages need stronger clause-level relevance inside an already correct document. The Roman Marathi IT case requires a separate improvement in candidate discovery. The fixture cannot establish whether transliteration, vocabulary coverage or cross-language embedding alignment caused that miss.

## Pilot acceptance matrix and decision

| Gate | Required | Best continuation | State |
| --- | ---: | ---: | --- |
| Document Recall@30 | 40/42 and preserve 41/42 | 41/42 | Pass |
| Documentary Hit@5 | 38/42 | 36/42 | Short by two |
| Supporting passage in full pool | At least 40/42, prefer 41/42 | 41/42 | Pass |
| Supporting passage in package | 40/42 | 37/42 | Short by three |
| Supporting-passage Hit@5 | 36/42 | 29/42 | Short by seven |
| No major language regression | Preserve prior input-form performance | Roman Marathi documents 3/6 versus Stage 3B pilot 6/6 | Open |
| Source and disclosure controls | No observed violation and protected scope tests | Zero flags in the replay. Full promotion controls remain open | Partially verified |
| Normal retrieval P95 | Under 2 seconds | 392 ms in replay | Pass, isolated |
| Engineering confirmation and integration | Pilot gates, reliability and fresh suite pass first | Awaiting a qualified pilot | Open |

**Stage 3C is incomplete.** D gained two top-five documents, one package hit and one top-five passage over the enriched replay baseline. The pilot targets called for at least four, four and eight additional successes respectively. The evidence supports retaining the corrected selector, field-aware reranker and passage-informed document order as offline experiments. The public application keeps the existing deterministic path. The new 70-case engineering set, the protected promotion suite and the integrated 350-case rerun are gated on pilot qualification. The independent Phase 7 benchmark remains reserved, and C092 remains pending independent adjudication.

The smallest next decision is whether to evaluate a clause-level relevance method against the existing 41/42 candidate pool under the same latency and language gates. Its priority is the eight passages already packaged below fifth and the four omitted after discovery. The remaining Roman Marathi discovery miss merits a separate transliteration and technical-terminology diagnostic before any broader corpus work.

## Application reliability and database integrity

The 19-case Stage 2 application workload completed seven consecutive measured runs on the unchanged route. Both five-user runs include the historical `grounding-12`, `grounding-30` and `grounding-37` cases.

| Run | First-attempt passes | Request P95 | Peak checked-out connections | Checked out afterward |
| --- | ---: | ---: | ---: | ---: |
| Sequential 1 | 19/19 | 5.82 s | 1 | 0 |
| Sequential 2 | 19/19 | 7.32 s | 1 | 0 |
| Sequential 3 | 19/19 | 5.16 s | 1 | 0 |
| One user | 19/19 | 5.24 s | 1 | 0 |
| Three users | 19/19 | 16.08 s | 3 | 0 |
| Five users, first run | 19/19 | 16.21 s | 5 | 0 |
| Five users, second run | 19/19 | 18.84 s | 5 | 0 |

All 168 retrieval operations completed without an unexpected statement cancellation, connection failure, pool timeout or cumulative deadline. Every response signature matched the first sequential run. These are application request latencies, including multi-turn cases and their retrieval operations. The five-user tail is still high even though the error and cleanup criteria passed. Stage 3B's earlier 16/19 attempt remains recorded. [Stage 3B reliability history](PHASE_7_STAGE_3B_MULTILINGUAL_AND_PASSAGE_RETRIEVAL_REMEDIATION_REPORT.md)

The separate concurrent pilot sent the first 19 frozen cases through the original enriched retrieval and through D using one shared encoder instance. Each comparison returned 19/19 packages. Document, candidate and passage ranks matched each method's one-user result. All four pools returned to zero checked-out connections.

| Experimental method | Workers | Median | P95 | Doc / passage Hit@5 |
| --- | ---: | ---: | ---: | ---: |
| Enriched retrieval | 1 | 217 ms | 269 ms | 17/19 · 12/19 |
| Enriched retrieval | 5 | 728 ms | 2,104 ms | 17/19 · 12/19 |
| Enriched retrieval plus selected reranking | 1 | 289 ms | 376 ms | 18/19 · 13/19 |
| Enriched retrieval plus selected reranking | 5 | 992 ms | 1,528 ms | 18/19 · 13/19 |

The observed median increased by 72 ms at one worker and 264 ms at five workers. The process peaked at approximately 668 MiB. These are small paired samples with different tails. The lower observed reranked P95 at five workers needs more measurements before it can support a performance claim. The pilot sample tests actual candidate code in the benchmark process. The historical 19-case runs verify the existing application path. Production integration of D remains gated by retrieval quality.

The final continuation unit and targeted knowledge tests passed 36/36. The controlled PostgreSQL cancellation and disconnect recovery test passed on a disposable database, including reuse of the outer transaction, reconnection and zero checked-out connections. The test emitted the existing Starlette test-client deprecation warning. The disposable database was removed after the test. Ruff lint and formatting, and `git diff --check`, passed. The earlier targeted Phase 2 checks, archive guidance suite and Chromium smoke results are listed above. The full promotion regression suite remains gated by the pilot result.

The closing PostgreSQL fingerprint matched the opening and Stage 3B for the 246 structured facts, six reviewed documentary facts, 19,355 original chunks and 19,355 vectors. It also matched all document, version, source and evidence provenance tables. PostgreSQL 17.12, pgvector 0.8.7, migration `0005_documentary_facts` and the two-second statement timeout were verified. PostgreSQL had restarted since the opening snapshot. The live chat status reported deterministic generation. Stage 3C used US$0 in API inference.

## GitHub verification

The known synchronized pilot checkpoint is `f47c9ca08230bd80902f89cab487573cbf733b3c`. Its ingestion, backend, frontend and Compose jobs all passed. Confirm the four jobs on the continuation evidence commit after synchronizing `master`. [Pilot checkpoint run](https://github.com/Atharva2007create/MMCOE-Vector/actions/runs/50837079303) · [Master Foundation checks](https://github.com/Atharva2007create/MMCOE-Vector/actions/workflows/ci.yml?query=branch%3Amaster)

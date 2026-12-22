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

## Final Stage 3 evidence selection

**Opening checkpoint**. Local and GitHub master matched `1e346e3cf701e77ab02c76e5523b46c57ff9e1e9`. Ingestion, backend, frontend and Compose passed on [run 50979387160](https://github.com/Atharva2007create/MMCOE-Vector/actions/runs/50979387160). The restart left all three services healthy according to the owner's Docker check. The session could not read the Windows engine pipe. Direct checks confirmed backend and database readiness, deterministic chat availability and frontend HTTP 200. PostgreSQL 17.12 reported pgvector 0.8.7, Alembic `0005_documentary_facts` and a two-second statement timeout.

### What was frozen and what went to Groq

The [protocol](../../benchmarks/phase7-stage3c/selector-protocol.md) covers all 13 prior top-five misses and one successful non-FRA control per language form. The requests use synthetic questions and reviewed official evidence. Public chat, student records, gold IDs, case IDs and answer labels were excluded. The input builder combined the original question, developer-written English paraphrases, applicable scope fields and archived excerpts with their headings. This diagnostic was developed after inspecting the exposed questions. Its paraphrases are a manual intervention. The separate zero-call control measures the effect of omitting them. No automatic translation quality can be inferred.

The compact shortlist searched across the saved D pool. Excerpt IDs bind an individual source window and its literal text. Review of the initial proposals caught a student roster missed by the generic archive filter. Extra exclusions removed it and other personal material before transmission. The sender re-resolved the remaining excerpts against the active archive and checked the full request digests. One bulk setup query hit SQLSTATE 57014 before inference. Authority-batched reads reproduced the same 7,610-unit manifest without changing the timeout. The original 246 structured facts, six documentary facts, 19,355 chunks and 19,355 embeddings and all tracked provenance hashes matched before and after the diagnostic and after the restart.

The private one-shot runner used the existing Stage 1 qualification ledger and Free Plan credentials. Each of the 20 requests started at least 21 seconds apart. All 20 returned valid structured responses without retries, fabricated IDs or observed restricted disclosures. Usage was 27,579 prompt and 10,250 completion tokens, including 8,600 reasoning tokens, for 37,829 total at **US$0**. The last response reported 80 daily requests remaining at that time. This is historical usage, not a current quota guarantee. Post-restart verification matched all 20 recorded request hashes, responses, usage and the original ledger digest. No requests were repeated. [Groq limits](https://console.groq.com/docs/rate-limits) · [Recorded outputs and timing](../../benchmarks/phase7-stage3c/selector-results.json)

### Independent label scoring on the exposed sample

| Method, 20 cases | Doc @30 / @5 | Pool / input | In package | Passage @1 / @5 | Median / P95 ms |
| --- | ---: | ---: | ---: | ---: | ---: |
| D replay | 19 / 14 | 19 / — | 15 | 3 / 7 | 342 / 406 |
| Compact order without paraphrases | 19 / 14 | 19 / 12 | 15 | 4 / 10 | 673 / 867 |
| Compact order with paraphrases | 19 / 18 | 19 / 17 | 19 | 9 / 13 | 712 / 1,197 |
| GPT-OSS with paraphrases merged into D | 19 / 18 | 19 / 17 | 18 | 15 / 16 | 2,085 / 2,422 |

The model received 199 excerpt anchors, 7–14 per request. Of the 17 inputs containing registered support, 16 retained it in the primary or additional evidence. The returned anchors alone achieved 15 first and 16 top-five hits. Nine prior misses recovered and all seven passing controls stayed in the first five. Comparing with identical shortlists isolates three extra top-five hits from the model and one lost package. The other six net hits over D already appeared in the compact order with the English paraphrases. Model-only latency was 1,365 / 1,801 ms median / P95. Combined times add measured packing, inference and merge to D's saved per-query retrieval time. They exclude developer translation, quota spacing and setup.

**Applicability**. The model abstained once. Of the other 19 first primary choices, 17 matched the expected source version. Of 30 primary and condition IDs, 26 matched the source version and 18 matched the exact label. Engineering review found one alternative row representing the same link, seven partial or related references and four unsupported uses. The latter were a training collaboration treated as a condition for an incubation link, an unspecified programme treated as engineering, the wrong portal year and a notice issue date presented as deadline support. No original grade was changed. [Review by anchor](../../benchmarks/phase7-stage3c/selector-review.json)

The material applicability gate failed. The remaining 14 hosted cases were not authorized by the frozen continuation rule. The private 16/20 result cannot qualify public Groq or substitute for a local 42-case test.

### Why the four hosted misses persisted

| Case | Diagnosis | Local correction and limit |
| --- | --- | --- |
| Roman Hindi, direct second-year matrix | The 2024 portal's 2023–24 matrix was in the model input. The model preferred the 2025 portal's 2024–25 matrix. A visible year in the link text was mistaken for the year of the archive. | Require the requested year on the official HTTPS portal host and match its route. The [2024 DSE portal](https://dse2024.mahacet.org.in/dse24/) and the matrix label represent different fields. |
| Mixed Marathi, extension | A table excerpt supplied a differently formatted date. The literal sentence was missing. The engineering date cannot be presumed to answer an unspecified course. | Keep the programme alternatives separate. Registration, admission and upload dates are distinct fields. |
| Native Marathi, extension | The exact supporting sentence was absent from the supplied excerpts. The model used the date on the notice instead of the deadline. | Pair actual deadline fields with dated prose in the same notice. The 1 October issue date is insufficient. Both languages require clarification because the notice separates 21 October 2024 for architecture from 23 October for engineering. |
| Roman Marathi, IT objective | The correct department page was in the pool, but its objective section was absent. No reranker confined to the pool could recover it. | For an explicitly named branch and objective, look up existing objective sections within up to three matching department versions, adding at most eight spans. |

The two extension labels are **proposed for independent adjudication**. Both retain the original strict marker `२१.१०.२०२४`. Retrieving it earns a retrieval hit. It cannot justify a single deadline for every programme. The local selector flags both as `clarify_programme`. No label or original grade changed. C092 remains separate and pending.

### Paired passage ranks

A dash means absent. D and Groq are package positions. Input is the rank of the first registered excerpt in the compact shortlist before opaque-ID sorting. The last column uses only local features, without manual paraphrases. Rows are the original 20 cases.

| Case | D pool | Input | D | Groq merge | Local |
| --- | ---: | ---: | ---: | ---: | ---: |
| incubation-centre-english | 2 | 1 | 2 | 1 | 2 |
| cet-mba-lateral-helpdesk-mixed-mr | 1 | 2 | 1 | 1 | 4 |
| dbt-popup-guidance-roman-hi | 3 | 6 | 3 | 2 | 3 |
| dbt-course-label-support-roman-mr | 7 | 1 | 7 | 1 | 7 |
| nta-2026-archive-bulletin-mixed-hi | 14 | 7 | 14 | 1 | 3 |
| cet-extension-date-mixed-mr | 13 | — | 13 | 6 | 1 |
| dbt-ebc-processing-guide-native-hi | 2 | 3 | 2 | 1 | 4 |
| nta-2025-syllabus-accessible-roman-mr | 37 | 1 | — | 1 | 1 |
| computing-student-chapter-history-mixed-hi | 1 | 1 | 1 | 1 | 1 |
| cet-cap-ii-all-india-native-hi | 7 | 3 | 7 | 1 | 7 |
| nta-general-helpdesk-native-mr | 156 | 7 | — | 1 | 1 |
| cet-dse-archive-matrix-roman-hi | 44 | 6 | — | — | 1 |
| it-education-objective-roman-mr | — | — | — | — | 1 |
| campus-training-audience-native-hi | 29 | 1 | — | 1 | 1 |
| udaan-exhibition-roman-mr | 8 | 1 | 8 | 1 | 1 |
| innovation-council-functions-mixed-mr | 6 | 1 | 6 | 1 | 6 |
| dbt-mandatory-field-guide-native-hi | 23 | 1 | 23 | 1 | 23 |
| pragati-entry-year-native-mr | 3 | 2 | 3 | 1 | 1 |
| cet-extension-date-native-mr | 15 | — | 15 | 15 | 1 |
| nta-oci-registration-roman-mr | 1 | 1 | 1 | 1 | 1 |

The first local scope check reached 11/20 top-five. The corrected local method matched the private total of 16/20 with a different error set. It recovered the four private misses but lost four of the model's other successes. The model and local scores cannot be combined by taking the better rank per question. Local input after eligibility and section expansion contained support for all 20. All 20 packages retained it, 11 ranked first, 19 documents ranked in the first five and all seven original diagnostic controls stayed in the first five.

### Exposed development pilot

The local candidate uses D's hybrid E5-small pools and normalized 48-window rerank. It checks scope before selecting passages. It uses corroborating terms in the title, section and quoted text for requests involving quantities, contact information or document links. There is no benchmark ID, expected source or expected year lookup in the selector. MMCOE year-specific material requires verified status, an official host and matching academic years on the source and record. No substitution from a different academic year is allowed. Each 2026–27 fact still requires individual official evidence. A retrieval candidate alone does not authorize an answer. The verified FRA row route stays separate.

The 42-case replay reused 20 local selections and eight exact-row evaluations. It scored the other 14 documentary cases from the saved pool. A console formatting error on the exact-row log interrupted serialization of the first full replay. Only the uncached local work needed another pass. The stored report includes D's recorded latency and the measured selection cost. Median was 639 ms and P95 was 780 ms. [First trial](../../benchmarks/phase7-stage3c/scope-results.json) · [Corrected diagnostic](../../benchmarks/phase7-stage3c/scope-corrected.json) · [Complete pilot](../../benchmarks/phase7-stage3c/scope-pilot.json)

| Measure | D | Local | Minimum | Change |
| --- | ---: | ---: | ---: | ---: |
| Document @30 | 41 | 41 | 40 | 0 |
| Document @5 | 36 | 40 | 38 | +4 |
| Passage in candidate pool | 41 | 41 | 40 | 0 |
| Passage in package | 37 | 41 | 40 | +4 |
| Passage @1 | 23 | 27 | — | +4 |
| Passage @5 | 29 | 37 | 36 | +8 |

All numerical gates and the required net gains of 2 documents, 3 packages and 7 passages passed on the exposed set. One previously passing case outside the seven fixed controls regressed. A broad roster exclusion suppressed the AI and Data Science chapter history in mixed Hindi. The previously absent IT objective replaced it in the aggregate pool count. The other four misses were still present at ranks 7, 7, 6 and 23 in the table above. There were zero flagged privacy or explicit filter conflicts. This automated check cannot establish correctness of every candidate fact.

| Group | Private input / @5 / cases | Local doc @30 / @5 | Pool / package | Passage @1 / @5 | Local cases |
| --- | ---: | ---: | ---: | ---: | ---: |
| English | 1 / 1 / 1 | 6 / 6 | 6 / 6 | 4 / 6 | 6 |
| Native Hindi | 4 / 4 / 4 | 6 / 5 | 6 / 6 | 2 / 4 | 6 |
| Native Marathi | 2 / 2 / 3 | 6 / 6 | 6 / 6 | 5 / 6 | 6 |
| Roman Hindi | 2 / 1 / 2 | 6 / 6 | 6 / 6 | 4 / 6 | 6 |
| Roman Marathi | 4 / 4 / 5 | 6 / 6 | 6 / 6 | 5 / 5 | 6 |
| Mixed Hindi | 2 / 2 / 2 | 5 / 5 | 5 / 5 | 4 / 5 | 6 |
| Mixed Marathi | 2 / 2 / 3 | 6 / 6 | 6 / 6 | 3 / 5 | 6 |
| MMCOE | 6 / 6 / 7 | 11 / 11 | 11 / 11 | 8 / 10 | 12 |
| CET Cell | 3 / 2 / 5 | 8 / 8 | 8 / 8 | 4 / 7 | 8 |
| MahaDBT | 4 / 4 / 4 | 7 / 6 | 7 / 7 | 2 / 5 | 7 |
| NTA JEE | 4 / 4 / 4 | 7 / 7 | 7 / 7 | 6 / 7 | 7 |
| FRA | — | 8 / 8 | 8 / 8 | 7 / 8 | 8 |

The sample is exposed and intentionally weighted towards prior failures. The private and local columns use different sample sizes. The 42-case gates only qualified the local candidate for confirmation.

### Full eligible archive and fresh confirmation

The supplementary build completed locally. No knowledge-base write, corpus rebuild, model download or re-encoding of the valid original matrix was needed. The archive produced 20,534 active chunk-to-evidence rows before parent filtering. The pilot cap was removed. Parent checks excluded 2,309 rows for disclosure, duplicate content or repeated navigation. The window checks then excluded another 449 spans. Of 30,218 staging windows, 10,253 mapped to the existing matrix. Deduplication of the rest required 18,953 new context vectors. The pinned quantized E5-small encoder took 1,787.94 seconds. The local files are ignored by Git.

The second read-time mask removed 6,673 windows before building any dense, lexical or section search structure. It covers generic club membership rosters, identifying columns, contact details and high-risk lists. An observed club table used the heading “Name of Member” without saying “student”. The final index had **23,545 searchable windows in 425 versions** including 12,348 MMCOE, 4,032 CET Cell, 6,394 MahaDBT and 771 NTA JEE windows. Verified FRA fee rows are resolved separately from PostgreSQL. The source query requires active versions, evidence and chunks and excludes withheld versions. The loader checks original matrix bytes, model files, source identities and context, progress, shape, finite values and unit norms. Offline tests check that withheld records and synthetic rosters cannot enter the index. These filters have false positives and cannot certify every possible disclosure pattern.

The independent preflight and scoring process recovered the same eligible index identity. Peak evaluation process memory was 1,339,932,672 bytes. The [fresh fixture](../../benchmarks/phase7-stage3c/fresh-confirmation.json) contains 35 distinct claims across 25 official versions, each in two different language forms. Seven forms have ten queries apiece. This is a developer-authored confirmation with paired observations. It is separate from the reserved independent Phase 7 set, which remained closed. The inherited scoring requires the expected active version and normalized original literal in a returned window. FRA rows additionally require the verified evidence ID and original printed cells. The runner received question text only. The required references, thresholds and questions were frozen before retrieval. There were no adjustments after seeing the results.

| SHA-256 | Value |
| --- | --- |
| Supplemental matrix | `b5d442a55b42a4c777d36285971c53fa68ec7ae6e134633d0029f43dfe898bd8` |
| Eligible index | `2d55a36788f91448a576f9db57ad584140e7d1cc1a0894fb661e5723da3a8605` |
| Confirmation | `b4a3185ac06e923bd0a8dead49bbab7f6d99b129c4a698e96ebd636e9b287686` |

| Fresh measure | Actual | Required | Decision |
| --- | ---: | ---: | --- |
| Document Recall@30 | 55/70 | 67/70 | Miss by 12 |
| Document Hit@5 | 47/70 | 63/70 | Miss by 16 |
| Supporting passage in pool | 48/70 | Diagnostic | 22 absent |
| Supporting passage in package | 38/70 | 67/70 | Miss by 29 |
| Supporting passage Hit@1 | 23/70 | Diagnostic | 32.9% |
| Supporting passage Hit@5 | 31/70 | 63/70 | Miss by 32 |
| Forms reaching 9/10 document Hit@5 | 2/7 | 7/7 | Mixed Hindi and mixed Marathi only |
| Observed privacy flags, explicit filter conflicts, service failures | 0, 0, 0 | 0 | Pass on these automated checks |

| Group | Cases | Doc @30 | Doc @5 | Pool | Package | Passage @1 | Passage @5 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| English | 10 | 8 | 8 | 8 | 8 | 6 | 8 |
| Native Hindi | 10 | 7 | 6 | 7 | 5 | 4 | 5 |
| Native Marathi | 10 | 7 | 3 | 4 | 2 | 0 | 0 |
| Roman Hindi | 10 | 8 | 8 | 7 | 6 | 3 | 4 |
| Roman Marathi | 10 | 5 | 3 | 4 | 1 | 0 | 0 |
| Mixed Hindi | 10 | 10 | 10 | 9 | 9 | 6 | 8 |
| Mixed Marathi | 10 | 10 | 9 | 9 | 7 | 4 | 6 |
| MMCOE | 20 | 18 | 14 | 17 | 13 | 9 | 12 |
| CET Cell | 14 | 10 | 8 | 9 | 6 | 3 | 5 |
| MahaDBT | 14 | 10 | 9 | 9 | 7 | 3 | 4 |
| NTA JEE | 12 | 11 | 10 | 7 | 6 | 3 | 4 |
| FRA | 10 | 6 | 6 | 6 | 6 | 5 | 6 |

**Where the 39 misses occurred.** A post-score read-only check resolved the source markers before and after the disclosure filters. Every failed grade is preserved in [the results](../../benchmarks/phase7-stage3c/full-results.json).

- Six misses were blocked by privacy screening. The 2024–25 physical scrutiny and fee refund notice had “Merit List” in its context, hiding two claim pairs. A long digit sequence in the JEE admit card FAQ parent hid a further pair. These remain misses. An independently reviewed field-level extract would be required to restore them safely.
- Four fee questions did not dispatch to the exact FRA route. Two lacked a recognized regulatory authority and three lacked a recognized document-locator phrase, with one overlap. The exact route returned the right row in all six cases in which it was selected. The 6/10 result includes the four dispatch failures.
- Twelve more cases had an eligible marker that did not reach the final candidate pool. Ten other cases reached the pool but missed the 24-window package. The last seven landed at ranks 6–23. Improving ordering alone is insufficient.
- For each of native and Roman Marathi, six of ten cases lacked support in the pool. The other four lost it in packaging or top-five selection. This includes correctly retrieved documents with wrong internal windows. The mixed-language results do not establish Marathi generalization. Each form has a different ten-question mix, so differences cannot be attributed to language alone.

### Reliability and protected checks

Each worker performed the existing Stage 2 scenario and separately ran the local selector on its request. The combined success condition required both legs to finish without an execution failure. Selector results did not affect the application response. This measures concurrent execution, not integration or factual correctness. The fresh 70-query selector measured 672 ms median and 907 ms P95 including evidence selection. Startup and grading were excluded.

| Workload | Paired passes | Local selector P95 ms | Existing workload P95 ms | Unexpected timeouts | Checked out after |
| --- | ---: | ---: | ---: | ---: | ---: |
| Sequential 1 | 19/19 | 821 | 7,778 | 0 | 0 |
| Sequential 2 | 19/19 | 820 | 5,545 | 0 | 0 |
| Sequential 3 | 19/19 | 864 | 5,495 | 0 | 0 |
| One user | 19/19 | 823 | 5,451 | 0 | 0 |
| Three users | 19/19 | 2,401 | 19,928 | 0 | 0 |
| Five users A | 19/19 | 2,589 | 25,656 | 0 | 0 |
| Five users B | 18/19 | 5,206 | 25,024 | 1 | 0 |

**Reliability failed, 132/133 paired checks.** On the second five-user run the existing application leg of `grounding-37` encountered SQLSTATE 57014, a statement timeout. The candidate returned 24 windows in 3,085 ms. There were no other signature changes, connection failures, pool timeouts or retrieval deadline failures. The selector exceeded the two-second P95 goal under concurrent load. Its own execution completed 133/133 times. The [isolated recheck](../../benchmarks/phase7-stage3c/grounding-recheck.json) completed in 20.41 seconds with `information_unavailable`. The slowest observed query was keyword ranking at 1.54 seconds. The captured failed run did not identify the precise SQL statement, so that isolated observation cannot prove which statement timed out. The recheck does not replace the failed concurrent run.

A separate controlled 2.2-second sleep was cancelled under the unchanged two-second PostgreSQL limit. It returned `service_unavailable`, followed by an available exact fee read. There were zero outstanding connections. The controlled cancellation is excluded from the unexpected count. The final full archive and provenance fingerprints matched the opening snapshot, including all 246 structured facts, six reviewed documentary facts and 19,355 chunks and vectors.

- 338 non-integration Python tests passed across the backend and Stage 3C. Five PostgreSQL and chat integration tests passed on a disposable database, which was removed. All 28 live archive integration tests passed. Total **371 passed**. The test runs emitted warnings without failures.
- All 23 Stage 3C Python files passed Ruff checks and formatting. Frontend unit tests passed 10/10. Live Chromium passed the welcome, availability and backend health smoke test.
- The established public route was unchanged. Promotion-only replays, including the 350-case comparison, the full phase-specific benchmarks and the 91/91 numeric requalification, were withheld because the quality and reliability gates failed. Earlier benchmark scores remain historical.

### Stage 3 decision

**Open. Do not promote.** The measured local configuration needs no hosted inference or application credentials. It passed the exposed pilot and failed every fresh retrieval threshold and the second five-user run. Keep the established deterministic application and the private GPT-OSS boundary. No new inference or costs were incurred during recovery. Total API expenditure remained **US$0**. No application, frontend, model or original database change was made. No later stage or deployment was started.

Further work would require a decision on targeted multilingual scope and evidence coverage, safe official extracts and the concurrent timeout before another untouched confirmation. Public integration remains blocked. The implementation, tests, frozen fixture and results travel together in this evidence commit. Its exact GitHub SHA and four final job conclusions must be verified after the push against [master Foundation checks](https://github.com/Atharva2007create/MMCOE-Vector/actions/workflows/ci.yml?query=branch%3Amaster).

## Stage 3 integrated verification and decision

**Stage 3 remains open. Keep the existing deterministic route.** The complete local selector found the requested passage in the top five on **34/70** new questions against a minimum of 63. The seven reliability runs passed **133/133**. The most important distinction is that 64 correct passages reached the candidate pool, yet only 42 survived packaging. A successful database read or a relevant document alone cannot establish support for an answer.

The opening checkout and GitHub master matched `8b9b72a7b1a147e3ca49a5213d18494768f87137`. [Run 51041992748](https://github.com/Atharva2007create/MMCOE-Vector/actions/runs/51041992748) passed all four jobs. The operator confirmed all three Compose services healthy after restart. The local API reported database readiness and the frontend returned HTTP 200. Container log classification came from the host because this session could not use the Docker pipe.

### Acceptance scorecard

The earlier 70 questions have been examined during development. Only the last column measures the frozen selector on the new questions. All counts use the denominator at the top of the column. Document scores require the expected source version. Passage scores require the original supporting text or the specified verified FRA cells. P95 measures retrieval through evidence selection, excluding startup and grading.

| Measure | Prior pilot /42 | Current pilot /42 | Prior exposed /70 | Current exposed /70 | First new run /70 | Required on new run |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| Document Recall@30 | 41 | 41 | 55 | 70 | 62 | 67, short 5 |
| Document Hit@5 | 40 | 41 | 47 | 70 | 54 | 63, short 9 |
| Passage candidate recall | 41 | 41 | 48 | 70 | 64 | 67 diagnostic goal, short 3 |
| Support in package | 41 | 41 | 38 | 70 | 42 | 67, short 25 |
| Passage Hit@1 | 27 | 33 | 23 | 49 | 21 | Diagnostic |
| Passage Hit@5 | 37 | 41 | 31 | 68 | 34 | 63, short 29 |
| P95 ms | 779.58 | 749.35 | 907 rounded | 210.73 | 242.15 | Below 2,000, pass |

The pilot passed its original 40, 38, 40, 40 and 36 gates for document recall, document hits, candidate recall, package and passage hits. The scorer now applies those 42-case thresholds to the recorded pilot counts. The 70-case rubric and all observed ranks are unchanged. No prior top-five passage success was lost on either development set. The data science chapter history pilot case remains withheld by the personal-record screen.

**First-attempt engineering confirmation.** The [frozen fixture](../../benchmarks/phase7-stage3c/engineering-confirmation.json) contains 35 evidence families with two forms each across all five authorities. The 35 target versions do not occur in either development fixture. Labels were checked against archived text or structured cells before scoring. Disjoint versions do not guarantee disjoint vocabulary or topics. There was no independent human author or adjudicator. The [freeze record](../../benchmarks/phase7-stage3c/engineering-freeze.json) binds fixture `29264984913c7690350a5c71c9dc65fbba38bf431d95c82dd611e8953e5a85e4` to selector revision `07ea793197bb0e0e875bce3e26167394f6e4761bcb502e587c56c7fe2069e8b0`. The request interface receives the question without labels or diagnostic translations. No second sample was drawn. These cases are now exposed.

### Language and authority

Each development pair reports document hits followed by passage hits at five. The remaining columns give new-run counts. Pool means the correct evidence was present before packaging. Each language has ten questions per set.

| Form | Before D5/P5 | After D5/P5 | Doc30 | Doc5 | Pool | Package | P1 | P5 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| english | 8/8 | 10/10 | 9 | 9 | 10 | 7 | 2 | 6 |
| mixed-hi | 10/8 | 10/10 | 10 | 10 | 10 | 9 | 5 | 7 |
| mixed-mr | 9/6 | 10/10 | 10 | 9 | 10 | 8 | 4 | 7 |
| native-hi | 6/5 | 10/9 | 8 | 4 | 8 | 3 | 2 | 3 |
| native-mr | 3/0 | 10/10 | 7 | 4 | 7 | 3 | 2 | 2 |
| roman-hi | 8/4 | 10/9 | 8 | 8 | 9 | 4 | 2 | 3 |
| roman-mr | 3/0 | 10/10 | 10 | 10 | 10 | 8 | 4 | 6 |

Four of seven forms meet the 9/10 document gate. Native Hindi and native Marathi each miss it by five. Roman Hindi misses by one. On the new paired claims, **10/35** had both forms succeed at passage rank five, 14 had exactly one and 11 had neither. Development had both forms succeed on 33/35. The data support a language dependency as well as a problem shared across forms. Different families were tested across sets, so differences between columns are not paired gains on unseen queries. Native Marathi remains particularly weak, with three missing candidates, four further omissions and one low rank. Roman Marathi found all ten versions but lost two passages during packaging and two below fifth.

| Authority | New N | Before D5/P5 | After D5/P5 | Doc30 | Doc5 | Pool | Package | P1 | P5 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| MAHADBT | 14 | 9/4 of 14 | 14/13 of 14 | 12 | 10 | 11 | 6 | 2 | 4 |
| MAHA_CET | 16 | 8/5 of 14 | 14/13 of 14 | 16 | 13 | 16 | 9 | 1 | 5 |
| MAHA_FRA | 4 | 6/6 of 10 | 10/10 of 10 | 4 | 4 | 4 | 4 | 4 | 4 |
| MMCOE | 24 | 14/12 of 20 | 20/20 of 20 | 18 | 18 | 21 | 18 | 11 | 17 |
| NTA_JEE | 12 | 10/4 of 12 | 12/12 of 12 | 12 | 9 | 12 | 5 | 3 | 4 |

FRA was exact on all four new cases. CET and NTA show how often discovery succeeds while clause selection fails. Together these authorities produced the correct candidate in 28/28, a package hit in 14/28 and a top-five hit in 9/28. The structured route cannot stand in for documentary support.

### Verified causes and changes

The [case audit](../../benchmarks/phase7-stage3c/failure-audit.json) records all 39 original questions, detected language and script, canonical terms, constraints, source/version, clause or row, archive and eligibility checks, earlier ranks, oracle result, English comparison, corrected ranks and decision. All 39 labels were located in retained evidence. Of 33 originally eligible cases, pinning the correct version or fee record located support in all 33, with 19 in the first five. The other six remained excluded from the old oracle. Using faithful English questions recovered 20 of 37 non-English failures on the old engine. The two originally English failures remained failures. These controls separate language and routing effects from within-document competition. They never supplied input to the qualifying selector.

| First failure | Old misses | Recovered at five | English diagnostic hits | Correct-version top five | Remaining |
| --- | ---: | ---: | ---: | ---: | --- |
| Privacy exclusion | 6 | 6 | 0 | Excluded | None |
| FRA dispatch | 4 | 4 | 1 | 4 | None |
| Discovery | 12 | 11 | 7 | 5 | OBC fee and CAP condition, native Hindi, now rank 7 |
| Packaging | 10 | 9 | 6 | 6 | MBA duration, Roman Hindi, now rank 6 |
| Final ordering | 7 | 7 | 6 | 4 | None |
| Total | 39 | 37 | 20 | 19 | Two low ranks |

1. **Interpretation.** The previous rankings often missed the administrative concept behind a Marathi or Hindi expression. The local interpreter preserves the original query, extracts explicit constraints, normalizes Indic and Roman spelling variants, expands official terms and acronyms, and separates complementary requests. Original and normalized E5 scores compete for each window. This bounded vocabulary has incomplete coverage of unseen phrasing. No model migration, manually supplied runtime translation or question-to-answer mapping was used.
2. **Discovery.** The global pool combines dense retrieval with inverse-frequency term matching and title, section, authority, programme and year features. Up to 160 fused and 80 candidates per complementary view precede bounded recovery in up to 14 promising versions. Short versions of up to 128 windows in the first ten can contribute every eligible section. This preserves another path when a clause is weak globally. The selector searches 23,589 eligible windows across the retained archive. The restricted pilot index was not used for qualification.
3. **Structured queries and applicability.** Recognized FRA row requests use verified evidence. The selector checks institution codes, category and quota restrictions, year and programme consistency. Missing or conflicting inputs trigger clarification or a scoped refusal. General regulations stay documentary. Portal labels cannot replace a printed year. Both ambiguous extension questions retained programme clarification. MMCOE 2026–27 requires evidence for the specific record and cycle. Nothing was carried forward from a prior year.
4. **Ranking and packaging.** Clause type, authority, exact entities, titles, numerical and temporal signals compete within the bounded pool. Complementary clauses may be retained together. The existing budget stays at 24. Duplicate text is removed within provenance scope and wholly covered intervals within the same parent are skipped. Partial overlap and common parent identity alone do not exclude another clause. No fixed per-source quota guarantees a place. All ten earlier package omissions now reach the package. The new failures below show the limit of this improvement.
5. **Privacy.** Four prior CET cases concern the same schedule's facilitation-centre instruction and refund condition. The title mentions a merit list. Only screened institutional prose from a permitted schedule qualifies. Two JEE questions refer to the same FAQ instruction on sending admit cards. Only a continuous passage ending before the contact block qualifies. The original mixed body and record metadata do not travel with it. A closed set of CET course fields distinguishes a course name from a personal name. No student list, contact table or generic name field was authorized. Tests include allowed prose, rejected personal records and stripped metadata. Zero observed privacy failures or source conflicts on the pilot and both 70-question sets. This is bounded test evidence.

The original 18,953 supplementary E5-small representations were retained. The archive lookup verifies the original active set of 23,545 windows and the matrix fingerprints. Forty reinstated institutional windows reuse existing representations. Four source-bound excerpts required their own vectors because the excluded parent representations include content removed from the safe text. The four cover a CET brochure, the MMCOE grievance order, an NTA helpdesk heading and the JEE FAQ. Their parent, version, offsets and hashes are recorded under `clean` in the [measurement record](../../benchmarks/phase7-stage3c/integrated-results.json). The additional vectors and raw archive lookup stay local. No stored knowledge row or vector was regenerated.

### Controlled comparisons

Each row disables a feature group on the same exposed 70 questions. Interactions prevent adding these differences together. The raw variant also removes derived scope and concept signals. The global variant removes within-document recovery and complementary clause insertion. The full record contains case gains and losses.

| Configuration | Doc30 | Doc5 | Pool | Package | P1 | P5 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| raw | 68 | 60 | 67 | 47 | 33 | 43 |
| no_metadata | 67 | 62 | 70 | 66 | 38 | 55 |
| global | 70 | 70 | 69 | 69 | 49 | 68 |
| no_clause | 70 | 70 | 70 | 66 | 45 | 58 |
| Full | 70 | 70 | 70 | 70 | 49 | 68 |

The largest measured exposed differences were 25 passage hits from query processing, 13 from metadata and 10 from clause scoring. Bounded document recovery added one candidate and one package hit with no net change in top-five hits. Intermediate development checkpoints scored 26/42 and 58/70, then 35/42 and 68/70 before the final 41/42 and 68/70. These revisions changed multiple features. They do not isolate a causal effect of the four excerpt vectors. The previous 20-request private GPT-OSS diagnostic was preserved without replay. **New hosted requests 0. Additional API cost US$0.**

### Earlier failures, paired one by one

Zero means the target did not appear in that list. D is document rank, C is candidate rank and P is rank in the returned package. Oracle is the old candidate rank with the expected version isolated or the matching verified fee row selected. EN is the old package rank for the English comparison. P from one to five meets the passage criterion.

| Case | First failure | Old D | Old C | Old P | Oracle | EN | New D | New C | New P |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| library-phone-roman-mr | package | 16 | 39 | 0 | 2 | 1 | 1 | 1 | 1 |
| hostel-solar-native-mr | discovery | 1 | 0 | 0 | 1 | 1 | 1 | 1 | 1 |
| mechanical-reading-roman-mr | package | 24 | 58 | 0 | 1 | 1 | 1 | 1 | 1 |
| library-tools-mixed-mr | package | 14 | 45 | 0 | 2 | 0 | 1 | 1 | 1 |
| library-tools-native-mr | package | 14 | 54 | 0 | 2 | 0 | 1 | 1 | 1 |
| electrical-nep-roman-hi | ranking | 3 | 8 | 8 | 1 | 1 | 1 | 1 | 1 |
| library-founding-roman-mr | discovery | 0 | 0 | 0 | 2 | 1 | 1 | 1 | 1 |
| guidance-individual-native-mr | discovery | 0 | 0 | 0 | 3 | 1 | 1 | 1 | 1 |
| mba-duration-roman-hi | package | 2 | 42 | 0 | 27 | 5 | 1 | 6 | 6 |
| mca-nationality-roman-mr | package | 1 | 52 | 0 | 20 | 0 | 1 | 1 | 1 |
| design-relaxation-native-hi | package | 8 | 59 | 0 | 2 | 1 | 1 | 1 | 1 |
| nursing-penalty-native-mr | discovery | 15 | 0 | 0 | 2 | 0 | 1 | 2 | 2 |
| engineering-centre-english | privacy | 0 | 0 | 0 | excluded | 0 | 1 | 4 | 4 |
| engineering-centre-roman-hi | privacy | 0 | 0 | 0 | excluded | 0 | 1 | 2 | 2 |
| engineering-refund-native-hi | privacy | 0 | 0 | 0 | excluded | 0 | 3 | 4 | 4 |
| engineering-refund-roman-mr | privacy | 0 | 0 | 0 | excluded | 0 | 1 | 1 | 1 |
| mca-venue-native-mr | ranking | 4 | 23 | 23 | 6 | 5 | 1 | 2 | 2 |
| jee-post-roman-hi | privacy | 1 | 0 | 0 | excluded | 0 | 1 | 1 | 1 |
| jee-post-mixed-mr | privacy | 1 | 0 | 0 | excluded | 0 | 1 | 1 | 1 |
| jee-login-roman-mr | discovery | 2 | 0 | 0 | 132 | 2 | 1 | 2 | 2 |
| jee-coordinate-mixed-hi | ranking | 1 | 10 | 10 | 7 | 19 | 1 | 4 | 4 |
| jee-coordinate-native-hi | discovery | 0 | 0 | 0 | 37 | 19 | 1 | 2 | 2 |
| jee-application-mixed-mr | package | 5 | 26 | 0 | 4 | 13 | 2 | 3 | 3 |
| jee-application-native-mr | discovery | 20 | 0 | 0 | 9 | 13 | 2 | 2 | 2 |
| jee-correction-roman-mr | ranking | 4 | 14 | 14 | 1 | 1 | 1 | 1 | 1 |
| medical-quota-native-mr | ranking | 2 | 13 | 13 | 5 | 1 | 1 | 1 | 1 |
| minority-freshers-roman-hi | discovery | 0 | 0 | 0 | 53 | 3 | 1 | 3 | 3 |
| minority-freshers-mixed-mr | ranking | 1 | 6 | 6 | 3 | 3 | 1 | 4 | 4 |
| obc-girls-attendance-roman-mr | discovery | 0 | 0 | 0 | 38 | 1 | 1 | 1 | 1 |
| obc-fees-cap-mixed-hi | discovery | 3 | 0 | 0 | 5 | 0 | 2 | 4 | 4 |
| obc-fees-cap-native-hi | discovery | 0 | 0 | 0 | 8 | 0 | 2 | 7 | 7 |
| minority-location-native-mr | package | 8 | 108 | 0 | 7 | 3 | 1 | 2 | 2 |
| medical-renewal-roman-hi | ranking | 1 | 13 | 13 | 13 | 1 | 1 | 1 | 1 |
| obc-girls-stipend-native-hi | package | 3 | 84 | 0 | 8 | 1 | 1 | 1 | 1 |
| obc-girls-stipend-roman-mr | discovery | 0 | 0 | 0 | 64 | 1 | 1 | 1 | 1 |
| fra-me23-native-mr | dispatch | 0 | 0 | 0 | 1 | 0 | 1 | 1 | 1 |
| fra-mba25-roman-mr | dispatch | 0 | 0 | 0 | 1 | 1 | 1 | 1 | 1 |
| fra-mba25-english | dispatch | 0 | 0 | 0 | 1 | 0 | 1 | 1 | 1 |
| fra-mba23-native-mr | dispatch | 0 | 0 | 0 | 1 | 0 | 1 | 1 | 1 |

### First-run failure ledger

All 36 unsuccessful cases are listed once at the earliest observed passage loss. Six have no matching window in the final pool, 22 have support in the pool but outside the package, and eight are present below fifth. All 22 omitted targets were already below the first 24 before packaging. There is no evidence of a top-24 hit lost solely to deduplication. Twelve of those omissions and all eight low ranks occurred even with the correct document in the top five. Thus **20 of 54** top-five document successes lacked a top-five supporting passage. More candidate recall by itself cannot repair those 20.

The poor ranks for both forms of the EWS definition, website policy and NTA founder questions illustrate competition between clauses even when the relevant version can be found. The pool trace identifies the loss point. It does not establish a particular competing passage or prove why every window was missing. In particular, an absent candidate alone cannot distinguish an interpretation failure from a filtered span. The English rotating-internship case contained the expected passage at rank three while retaining `date_unresolved`. This counts under the frozen retrieval rubric only and does not establish a safe date answer.

| Case | Authority | Doc rank | Pool rank | Package rank | Loss |
| --- | --- | ---: | ---: | ---: | --- |
| institution-mission-english | MMCOE | 0 | 263 | 0 | Outside package |
| institution-mission-roman-hi | MMCOE | 0 | 0 | 0 | No candidate |
| parent-trust-native-hi | MMCOE | 0 | 100 | 0 | Outside package |
| naac-review-native-mr | MMCOE | 0 | 0 | 0 | No candidate |
| aircraft-design-roman-mr | MMCOE | 1 | 8 | 8 | Below fifth |
| research-workshop-native-mr | MMCOE | 0 | 0 | 0 | No candidate |
| sponsored-laboratory-native-mr | MMCOE | 0 | 124 | 0 | Outside package |
| question-options-mixed-hi | MAHA_CET | 1 | 13 | 13 | Below fifth |
| question-options-native-hi | MAHA_CET | 5 | 167 | 0 | Outside package |
| law-publication-mixed-mr | MAHA_CET | 4 | 14 | 14 | Below fifth |
| law-publication-native-mr | MAHA_CET | 13 | 153 | 0 | Outside package |
| agriculture-publication-roman-hi | MAHA_CET | 1 | 10 | 10 | Below fifth |
| hotel-bachelors-native-hi | MAHA_CET | 9 | 70 | 0 | Outside package |
| hotel-masters-native-mr | MAHA_CET | 1 | 11 | 11 | Below fifth |
| hotel-masters-mixed-hi | MAHA_CET | 2 | 43 | 0 | Outside package |
| ews-definition-roman-hi | MAHA_CET | 1 | 70 | 0 | Outside package |
| ews-definition-mixed-mr | MAHA_CET | 1 | 152 | 0 | Outside package |
| speech-programme-native-hi | MAHA_CET | 14 | 578 | 0 | Outside package |
| craftsman-stipend-english | MAHADBT | 1 | 45 | 0 | Outside package |
| craftsman-stipend-roman-hi | MAHADBT | 0 | 97 | 0 | Outside package |
| border-domicile-native-hi | MAHADBT | 0 | 0 | 0 | No candidate |
| border-domicile-roman-mr | MAHADBT | 4 | 215 | 0 | Outside package |
| senior-merit-native-mr | MAHADBT | 21 | 0 | 0 | No candidate |
| hosteller-benefit-roman-hi | MAHADBT | 1 | 36 | 0 | Outside package |
| scheduled-caste-freeship-roman-mr | MAHADBT | 1 | 201 | 0 | Outside package |
| scheduled-caste-freeship-english | MAHADBT | 1 | 16 | 16 | Below fifth |
| sbc-course-limit-mixed-hi | MAHADBT | 2 | 8 | 8 | Below fifth |
| sbc-course-limit-native-hi | MAHADBT | 18 | 0 | 0 | No candidate |
| nta-founder-mixed-mr | NTA_JEE | 15 | 358 | 0 | Outside package |
| nta-founder-native-mr | NTA_JEE | 14 | 223 | 0 | Outside package |
| site-policy-english | NTA_JEE | 3 | 27 | 0 | Outside package |
| site-policy-roman-hi | NTA_JEE | 2 | 30 | 0 | Outside package |
| identity-advisory-native-hi | NTA_JEE | 15 | 79 | 0 | Outside package |
| exam-city-abroad-native-mr | NTA_JEE | 3 | 102 | 0 | Outside package |
| documents-issue-year-roman-hi | NTA_JEE | 2 | 41 | 0 | Outside package |
| architecture-scores-roman-mr | NTA_JEE | 4 | 16 | 16 | Below fifth |

### PostgreSQL reliability and latency

The earlier five-user failure was on the application leg of `grounding-37`. The saved trace recorded SQLSTATE 57014. The operator's historical Docker log counts isolated one real keyword rank cancellation and one controlled sleep. The expensive step was cover-density ranking with `ts_rank_cd`. The full-text membership stage, active/version checks, indexes and connection policy remain unchanged. For at least ten distinct terms the backend now ranks at most 256 matching IDs per statement, down from 1,024. Other searches retain 1,024. Exact rows still precede partial rows, each batch retains its best N and the final merge preserves score and ID order. No timeout was raised.

The [paired plan](../../benchmarks/phase7-stage3c/keyword-plan.json) found 9,540 matching IDs. The measured batch used a primary key bitmap scan, heap reads and a sort. Its time fell from 150.353 to 63.104 ms and shared hits from 3,434 to 1,159. The same 30 IDs were returned in the same order. The cost is more statements across the full search, 40 versus 12. A single batch comparison does not imply an equivalent reduction in application latency.

Each worker ran the original scenario through the existing application services with the SQL correction and separately called the local candidate. Both legs had to succeed. Application times measure the historical workload through its service entry points, excluding browser and network overhead. Selector times cover retrieval only. The two legs are not a deployed end-to-end candidate.

| Workload | Paired pass | Selector median ms | Selector P95 ms | Application median ms | Application P95 ms | Normal timeouts | Connections left |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| sequential-1 | 19/19 | 137.18 | 292.04 | 181.06 | 8581.77 | 0 | 0 |
| sequential-2 | 19/19 | 138.43 | 305.12 | 141.66 | 8021.3 | 0 | 0 |
| sequential-3 | 19/19 | 161.4 | 277.47 | 147.83 | 9282.9 | 0 | 0 |
| users-1 | 19/19 | 157.85 | 295.36 | 157.77 | 10278.48 | 0 | 0 |
| users-3 | 19/19 | 252.93 | 430.26 | 365.14 | 23422.32 | 0 | 0 |
| users-5a | 19/19 | 207.48 | 388.08 | 315.6 | 20738.36 | 0 | 0 |
| users-5b | 19/19 | 218.91 | 313.36 | 310.93 | 19343.31 | 0 | 0 |

**133/133 paired, up from 132/133.** No normal cancellation, service error, leaked checkout or signature change across runs. Both five-user runs passed. Application P95 peaked at 23.42 s despite the candidate remaining below 431 ms in this workload. Multiple statements and retrieval calls can run in a single application scenario. The two-second statement cap and selector target do not guarantee a two-second user response.

A separate deliberate sleep caused the intended cancellation. The original probe reported false because it expected `exact_rows` while this candidate reports `decision=exact_row`. Its failed assertion remains under `recovery`. Only that probe was repeated with a check of the returned row, official source, programme and both year fields. The result under `recovery_verified` records 57014, safe unavailability, then one verified 2024–25 FRA B.Tech row, a two-second limit and zero checked-out connections. Neither deliberate cancellation enters the normal workload.

### Protected checks and database

[Verification evidence](../../benchmarks/phase7-stage3c/integrated-verification.json) covers the current deterministic application and its database. These results do not certify a promoted selector.

| Check | Measured | Disposition |
| --- | --- | --- |
| Phase 2 retrieval and structured | 30/30 and 13/13 | Preserved |
| Phase 3 deterministic | 154/154 | Preserved |
| Phase 4 multilingual and held out | 140/140 and 70/70 | Preserved |
| Phase 4 numerical, citation and consistency | 35/35, 220/220 and 20/20 | Preserved |
| Phase 4 safety and taxonomy | 21/21 and 47/47 | Preserved |
| Focused Phase 7 | 135/136 | Baseline preserved, C092 supporting source still disputed |
| Focused numerical and exposed numerical | 70/70 and 91/91 | Preserved, only labelled numeric subset of the 350 used |
| Python | 359 non-integration + 5 isolated PostgreSQL + 28 archive = 392/392 | 371 prior and 21 new |
| Frontend | 10/10 | Passed |
| Live Chromium | Welcome, chat availability and health | Passed |
| Static checks | Backend and benchmark Ruff checks and formatting, frontend ESLint, Prettier and TypeScript | Passed |

The benchmark directory and backend ran through pytest with `-m "not integration"`. PostgreSQL and chat integration tests used an isolated temporary database. Published-guidance integration tests used `MMCOE_ARCHIVE_VALIDATION=1` against the existing archive. The temporary test database alone was removed. Ruff ran from the backend directory for backend imports and against the Stage 3 directory using the backend configuration. An initial root-level cross-directory invocation misclassified application imports. No unrelated import was rewritten. Frontend checks used `npm test -- --maxWorkers=2`, `npm run lint`, `npm run format`, `npm run typecheck` and `node tests/browser-smoke.mjs`. The offline case audit, exposed comparisons, paired workload and frozen run are recorded by `failure_audit.py` and `integrated_check.py`. Existing checkpoint guards prevent accidental repeat scoring.

Archive hashes matched the opening snapshot before and after. PostgreSQL 17.12, pgvector 0.8.7, revision `0005_documentary_facts`, 384 dimensions, pinned multilingual E5-small. Counts and SHA-256 values follow.

| Table | Rows | Fingerprint |
| --- | ---: | --- |
| kb_fact | 246 | `8a9aaa8f08affc0767c9b322fbd2608ce620961f487ccb3ee40f6cae49b5a23f` |
| kb_chunk | 19355 | `cce85b1f682b8df81c2221f3ffdc8351566d7ad0c7ff9563b2a8617be37f381c` |
| kb_embedding | 19355 | `5c5793b53bea4c35ef4387facf80889d761ba2bff3bb07d7b3ddcd53940ac92f` |
| kb_source | 5 | `8ffe1a17a84e35860aca1543ee61b4b8fbba84e02d25f7f8f4dad29970662fe4` |
| kb_category | 47 | `03f2123fcc80de5bfdabee678da8cf6a3004767352b85b598bd82307bb3b20f2` |
| kb_domain | 15 | `81c9db6aa405c94037be8d86b07359634c0834d47f24d7922e13dbb55b906e10` |
| kb_version | 716 | `dd957dc9c09ca899ef3b5e1c3c6758425447e78012175300fca2ecb886c285a0` |
| kb_resource | 959 | `34f56adb42ece7d8409327c7413dac331c22bb950015ff039eb47c38340fe439` |
| kb_document | 699 | `34f9ba5ee307744cc6ba4093ff8d1215c820fe55b04387ffb9207019e708b92c` |
| kb_evidence | 20645 | `094b8a61228a78341ce2ae910d6a339c43125991b0382ed45af2223f86c0c64f` |
| kb_documentary_fact | 6 | `21efd0552ae1d349653c8cd3b76d698e7ac116238f1abf7a85786ad2c4dd0123` |

### Commit, rollback and disposition

The commit introducing [integrated-results.json](../../benchmarks/phase7-stage3c/integrated-results.json) is the final evidence checkpoint. Resolve its exact SHA with `git log -1 --format=%H --diff-filter=A -- benchmarks/phase7-stage3c/integrated-results.json`. [Master CI](https://github.com/Atharva2007create/MMCOE-Vector/actions/workflows/ci.yml?query=branch%3Amaster) must be checked against that SHA after the push. The opening run is separate from that check.

**Qualification failed.** No public selector switch, hosted generation, frontend change, new model, corpus rebuild or deployment. The only application code change is bounded SQL batching. The earlier ranking batch size can be restored independently. No candidate promotion or post-promotion evaluation is warranted. The remaining barrier is generalisation to new evidence families, particularly native-language interpretation and selection of the exact clause within a retrieved official document. Any future changes require a genuinely unseen qualification set at the same thresholds. C092 and the independent human reviews for P7-14 and P7-20 remain separate. No overall 48-criterion sign-off is implied. Stages 4 and 5 and Phase 8 remain untouched.

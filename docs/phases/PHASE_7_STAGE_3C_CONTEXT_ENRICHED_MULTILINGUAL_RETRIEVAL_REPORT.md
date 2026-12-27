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

## Stage 3 targeted specialist qualification and continuation

**Decision — keep Stage 3 open.** Neither private implementation meets the combined requirements. The public route stays on the existing deterministic implementation. No change to the application, hosted inference, database schema, embeddings or UI. No promotion or deployment. Additional API spend **US$0**.

This continuation starts from `90b1c08` ([opening CI](https://github.com/Atharva2007create/MMCOE-Vector/actions/runs/51106986774)). The first specialist uses two retrieval views, residual clause relevance and up to 18 joint scores. The correction screens the archive before constructing any package, bounds redundancy, preserves the leading direct hits on single-view searches and overlaps local translation with original retrieval. It removes the smaller cross-encoder from selection. Both keep the existing 24-window limit and original passage and source identities. Neither version generates answers.

### Scorecard

Each row has its own denominator. D30 and D5 are official document recall at 30 and hits at five. Pool means supporting text found anywhere in the ranked candidates, Package means included in 24 and P1/P5 are passage hits at one/five. Exact verified fee rows use the original row checks. A document match alone earns no passage credit.

| Evidence | N | D30 | D5 | Pool | Package | P1 | P5 |
|---|---|---|---|---|---|---|---|
| Older / opening | 70 | 70 | 70 | 70 | 70 | 49 | 68 |
| Older / specialist | 70 | 70 | 70 | 70 | 70 | 46 | 62 |
| Older / correction | 70 | 69 | 68 | 69 | 68 | 50 | 67 |
| Latest exposed / opening | 70 | 62 | 54 | 64 | 42 | 21 | 34 |
| Latest exposed / specialist | 70 | 66 | 62 | 69 | 55 | 26 | 44 |
| Latest exposed / correction | 70 | 62 | 56 | 63 | 50 | 21 | 36 |
| Pilot / opening | 42 | 41 | 41 | 41 | 41 | 33 | 41 |
| Pilot / specialist | 42 | 41 | 41 | 41 | 41 | 32 | 41 |
| Pilot / correction | 42 | 41 | 40 | 40 | 40 | 32 | 40 |
| First specialist confirmation | 70 | 64 | 56 | 63 | 55 | 41 | 50 |
| Disjoint-version subset | 66 | 60 | 52 | 59 | 51 | 37 | 46 |
| Correction, separate unused-source probe | 14 | 12 | 9 | 13 | 9 | 3 | 4 |
| Required 70 | 70 | 67 | 63 | 67 | 67 | diagnostic | 63 |

The first specialist confirmation was frozen before scoring. All 70 saved rows agree with the append-only first attempt. The 35 source versions include 33 new versions and two previously seen FRA versions (MBA split and engineering total). The four FRA questions tested different fields and all four passed. Removing them gives 46/66 P5. Neither denominator establishes independent acceptance. The 70 questions were not reused to tune or score the correction.

| Original gap | Gate | Opening | Specialist on same 70 | Correction on same 70 | First 70 new, specialist | First 70 gate |
|---|---|---|---|---|---|---|
| Document R30 | 67 | 62 | 66 | 62 | 64 | Fail |
| Pool diagnostic | 67 | 64 | 69 | 63 | 63 | Fail |
| Roman Hindi D5 | 9 | 8 | 8 | 8 | 8 | Fail |
| Document D5 | 63 | 54 | 62 | 56 | 56 | Fail |
| Package | 67 | 42 | 55 | 50 | 55 | Fail |
| Passage P5 | 63 | 34 | 44 | 36 | 50 | Fail |
| Native Hindi D5 | 9 | 4 | 9 | 5 | 6 | Fail |
| Native Marathi D5 | 9 | 4 | 7 | 6 | 9 | Pass |

Per form, the three development columns give D5 / package / P5 out of ten. The final columns describe the first specialist confirmation only. Each form requires at least nine D5 hits.

| Form | Opening | Specialist | Correction | New D30 | New D5 | New pool | New package | New P1 | New P5 | D5 gate |
|---|---|---|---|---|---|---|---|---|---|---|
| english | 9 / 7 / 6 | 9 / 9 / 7 | 9 / 9 / 6 | 9 | 8 | 8 | 8 | 6 | 7 | Fail |
| mixed-hi | 10 / 9 / 7 | 10 / 9 / 8 | 10 / 9 / 7 | 10 | 9 | 10 | 9 | 8 | 9 | Pass |
| mixed-mr | 9 / 8 / 7 | 9 / 7 / 7 | 9 / 8 / 7 | 9 | 8 | 9 | 9 | 7 | 8 | Fail |
| native-hi | 4 / 3 / 3 | 9 / 9 / 8 | 5 / 5 / 4 | 9 | 6 | 10 | 5 | 4 | 5 | Fail |
| native-mr | 4 / 3 / 2 | 7 / 7 / 5 | 6 / 6 / 4 | 10 | 9 | 10 | 9 | 6 | 7 | Pass |
| roman-hi | 8 / 4 / 3 | 8 / 6 / 3 | 8 / 6 / 3 | 8 | 8 | 8 | 8 | 5 | 8 | Fail |
| roman-mr | 10 / 8 / 6 | 10 / 8 / 6 | 9 / 7 / 5 | 9 | 8 | 8 | 7 | 5 | 6 | Fail |

Four development questions labelled native Hindi are Marathi (question-options, speech-programme, sbc-course-limit and me-development). All frozen labels remain unchanged. The split cannot support a clean Hindi versus Marathi inference.

| First 70 by authority | N | D30 | D5 | Pool | Package | P1 | P5 |
|---|---|---|---|---|---|---|---|
| MAHADBT | 14 | 13 | 8 | 11 | 8 | 3 | 6 |
| MAHA_CET | 16 | 14 | 13 | 14 | 12 | 10 | 11 |
| MAHA_FRA | 4 | 4 | 4 | 4 | 4 | 4 | 4 |
| MMCOE | 32 | 29 | 27 | 30 | 27 | 21 | 25 |
| NTA_JEE | 4 | 4 | 4 | 4 | 4 | 3 | 4 |

### Specialist evidence and selection decision

[IndicTrans2 Indic–English distilled 200M](https://huggingface.co/ai4bharat/indictrans2-indic-en-dist-200M) used approved access, local SentencePiece and CTranslate2 INT8 on CPU. The MIT model was converted offline from pinned weights. The original question, filters and response language remain authoritative. The first 52 translations had a median of 574.8 ms and a measured process peak of 372.5 MiB. Four preliminary entity checks fell back (question-options, junior-merit, jee-application and jee-correction). A formatting or programme change can invalidate a plausible paraphrase. The correction checks whole Latin tokens, explicit slots, authority, years, numeric multisets and key programme terms before accepting a second view. These are conservative checks, with no guarantee of complete semantic equivalence.

| Native views | N | D30 | D5 | Pool | Package | P1 | P5 |
|---|---|---|---|---|---|---|---|
| last / baseline | 20 | 15 | 8 | 15 | 6 | 4 | 5 |
| last / english_oracle | 20 | 20 | 18 | 20 | 17 | 10 | 14 |
| last / machine_view_with_guard | 20 | 19 | 15 | 19 | 13 | 8 | 10 |
| last / joint_pipeline | 20 | 18 | 16 | 20 | 16 | 9 | 13 |
| pilot / baseline | 12 | 12 | 12 | 12 | 12 | 10 | 12 |
| pilot / english_oracle | 12 | 12 | 12 | 12 | 12 | 10 | 11 |
| pilot / machine_view_with_guard | 12 | 11 | 11 | 11 | 10 | 8 | 9 |
| pilot / joint_pipeline | 12 | 12 | 12 | 12 | 12 | 10 | 12 |

The faithful English oracle was diagnostic only. The guarded automatic view improved document and passage ranking on exposed questions but lost controls alone. The original and automatic views together restored 12/12 pilot controls in the specialist. Tightening the guard reduced accepted second views on the latest 70 from 17 to 9. Development replay used the previously saved translations. Timing gates use live model execution.
The [BGE reranker](https://huggingface.co/BAAI/bge-reranker-v2-m3) and [MiniLM L2](https://huggingface.co/cross-encoder/ms-marco-MiniLM-L-2-v2) ran locally. Each contrast panel used eight groups with a known positive and five competitors, so scores measure discrimination given the positive. They do not measure discovery.

| Model | Binary contrasts | Prior P5 | Original P5 | Normalized P5 | Combined P5 | Median six (ms) | Five concurrent range (ms) | Peak MiB |
|---|---|---|---|---|---|---|---|---|
| bge | 6/6 | 6/8 | 8/8 | 8/8 | 8/8 | 5577.5 | 14327.1–14669.9 | 1310.4 |
| l2 | 6/6 | 6/8 | 7/8 | 7/8 | 7/8 | 121.0 | 286.7–407.4 | 273.2 |

BGE exceeded the latency budget alone. L2 was faster but unreliable as a rank override. With original and translated retrieval the first queue got 55 packages and 42 P5. Strong joint weighting dropped P5 to 32. A separate lane comparison reached 54 packages and 43 P5 before the frozen specialist reached 55 and 44. Four non-translated older controls at rank four fell to ranks 8–10 because only three direct hits were reserved. Three translated controls fell from ranks 2–4 to 6–9. Protecting five direct hits recovered six of those seven, while losing the earlier MBA duration gain. It also excluded useful candidates under stricter scope and privacy rules. Neither the cross-encoder nor the replacement qualifies.

### Where support was lost

Opening and specialist results are paired by ID. Of 36 latest exposed misses, six lacked a supporting candidate. The specialist recovered five into the pool. All 22 package omissions had an original support position below the first 24. Twelve entered the new package and eight reached P5. Two of eight lower-ranked packaged hits reached P5. The latest specialist gained ten P5 hits with no losses. Its one package regression was law-publication-mixed-mr, which moved from 14 to 32 in the pool. The correction recovered that package.

The queue combines original and translated ranks, document-local residual term frequency and within-document leaders. Only 18 windows receive joint scores and only two competing proposals can displace the protected three. Beyond this shortlist a high-recall pool does little for ranking. In the first 70 new cases every packaged miss below fifth had the same pool and package rank. All eight omissions ranked 32–223. Their positions explain the truncation. The traces do not establish an individual model logit, the identity of every competitor or a counterfactual causal effect for those cases. There is no evidence of a blanket one-window-per-parent limit.

In the tables, D / pool / package are actual first supporting ranks, with a dash for absent. A document position can be missing even when lower-ranked supporting windows exist. The tables include all previous misses and every fall across a D30, D5, pool, package or P5 boundary on either comparison, including the pilot.

#### Latest exposed

| Case | Opening | Specialist | Correction | Specialist losses | Correction losses | Correction outcome |
|---|---|---|---|---|---|---|
| institution-mission-english | –/263/– | –/365/– | –/381/– | – | – | Outside 24 |
| institution-mission-roman-hi | –/–/– | –/–/– | –/–/– | – | – | Absent from pool |
| parent-trust-native-hi | –/100/– | 3/3/3 | –/–/– | – | D30, D5, pool, package, P5 | Absent from pool (parent blocked) |
| parent-trust-roman-mr | 3/3/3 | 3/3/3 | –/–/– | – | D30, D5, pool, package, P5 | Absent from pool (parent blocked) |
| naac-review-native-mr | –/–/– | –/184/– | –/–/– | – | pool | Absent from pool (second view withheld) |
| aircraft-design-roman-mr | 1/8/8 | 1/16/16 | 1/9/9 | – | – | Below fifth |
| research-workshop-native-mr | –/–/– | –/377/– | –/288/– | – | – | Outside 24 |
| sponsored-laboratory-native-mr | –/124/– | 1/1/1 | 1/2/2 | – | – | Hit |
| question-options-mixed-hi | 1/13/13 | 1/4/4 | 1/10/10 | – | P5 | Below fifth |
| question-options-native-hi | 5/167/– | 4/5/5 | 4/7/7 | – | P5 | Below fifth |
| law-publication-mixed-mr | 4/14/14 | 4/32/– | 4/18/18 | package | – | Below fifth |
| law-publication-native-mr | 13/153/– | 13/72/– | 13/236/– | – | – | Outside 24 (second view withheld) |
| agriculture-publication-roman-hi | 1/10/10 | 1/19/19 | 1/13/13 | – | – | Below fifth |
| hotel-bachelors-native-hi | 9/70/– | 4/5/5 | 9/33/– | – | D5, package, P5 | Outside 24 (second view withheld) |
| hotel-masters-native-mr | 1/11/11 | 1/5/5 | 1/14/14 | – | P5 | Below fifth (second view withheld) |
| hotel-masters-mixed-hi | 2/43/– | 2/32/– | 2/34/– | – | – | Outside 24 |
| ews-definition-roman-hi | 1/70/– | 1/53/– | 1/51/– | – | – | Outside 24 |
| ews-definition-mixed-mr | 1/152/– | 1/49/– | 1/47/– | – | – | Outside 24 |
| speech-programme-native-hi | 14/578/– | 1/1/1 | 14/220/– | – | D5, package, P5 | Outside 24 (second view withheld) |
| craftsman-stipend-english | 1/45/– | 1/10/10 | 1/6/6 | – | – | Below fifth |
| craftsman-stipend-roman-hi | –/97/– | 18/103/– | –/84/– | – | D30 | Outside 24 |
| border-domicile-native-hi | –/–/– | 4/20/20 | –/–/– | – | D30, D5, pool, package | Absent from pool (second view withheld) |
| border-domicile-roman-mr | 4/215/– | 4/131/– | 3/90/– | – | – | Outside 24 |
| senior-merit-native-mr | 21/–/– | 1/16/16 | 20/–/– | – | D5, pool, package | Absent from pool (second view withheld) |
| hosteller-benefit-roman-hi | 1/36/– | 1/61/– | 1/47/– | – | – | Outside 24 |
| scheduled-caste-freeship-roman-mr | 1/201/– | 1/199/– | 1/120/– | – | – | Outside 24 |
| scheduled-caste-freeship-english | 1/16/16 | 1/15/15 | 1/6/6 | – | – | Below fifth |
| sbc-course-limit-mixed-hi | 2/8/8 | 2/14/14 | 1/6/6 | – | – | Below fifth |
| sbc-course-limit-native-hi | 18/–/– | 6/112/– | 18/–/– | – | pool | Absent from pool (second view withheld) |
| nta-founder-mixed-mr | 15/358/– | 16/384/– | 15/383/– | – | – | Outside 24 |
| nta-founder-native-mr | 14/223/– | 2/6/6 | 3/14/14 | – | – | Below fifth |
| site-policy-english | 3/27/– | 3/4/4 | 3/6/6 | – | P5 | Below fifth |
| site-policy-roman-hi | 2/30/– | 2/6/6 | 2/6/6 | – | – | Below fifth |
| identity-advisory-native-hi | 15/79/– | 1/1/1 | 1/2/2 | – | – | Hit |
| exam-city-abroad-native-mr | 3/102/– | 1/1/1 | 1/2/2 | – | – | Hit |
| documents-issue-year-roman-hi | 2/41/– | 2/11/11 | 2/15/15 | – | – | Below fifth |
| architecture-scores-roman-mr | 4/16/16 | 4/10/10 | 4/13/13 | – | – | Below fifth |

#### Older exposed

| Case | Opening | Specialist | Correction | Specialist losses | Correction losses | Correction outcome |
|---|---|---|---|---|---|---|
| mba-duration-roman-hi | 1/6/6 | 1/5/5 | 1/8/8 | – | P5 | Below fifth |
| nursing-penalty-native-mr | 1/2/2 | 1/9/9 | 1/2/2 | P5 | – | Hit (second view withheld) |
| engineering-centre-english | 1/4/4 | 1/8/8 | 1/4/4 | P5 | – | Hit |
| engineering-refund-native-hi | 3/4/4 | 3/6/6 | 3/4/4 | P5 | – | Hit |
| mca-venue-native-mr | 1/2/2 | 2/9/9 | 1/2/2 | P5 | – | Hit (second view withheld) |
| jee-coordinate-mixed-hi | 1/4/4 | 1/8/8 | 1/4/4 | P5 | – | Hit |
| minority-freshers-mixed-mr | 1/4/4 | 1/9/9 | 1/2/2 | P5 | – | Hit |
| obc-fees-cap-mixed-hi | 2/4/4 | 2/10/10 | 6/32/– | P5 | D5, package | Outside 24 |
| obc-fees-cap-native-hi | 2/7/7 | 3/20/20 | –/–/– | – | D30, D5, pool, package | Absent from pool (second view withheld) |

#### Pilot

| Case | Opening | Specialist | Correction | Specialist losses | Correction losses | Correction outcome |
|---|---|---|---|---|---|---|
| industry-employability-partners-english | 1/1/1 | 1/1/1 | 25/–/– | – | D5, pool, package, P5 | Absent from pool (parent blocked) |
| data-science-chapter-history-mixed-hi | –/–/– | –/–/– | –/–/– | – | – | Absent from pool |

The only matching parent for the trust and industry-partnership evidence contains repeated titles. Quarantining the parent removed those supports, including the pilot hit. Other losses accompany missing second views or a drop in queue position. In particular, the speech programme fell from first to 220th and the hotel degree from fifth to 33rd with the fallback. The original-only question options and site policy passages moved below fifth. The correction should remain out of service.
#### First 70 new questions, all twenty P5 misses

| Case | D / pool / package | Loss | Search path |
|---|---|---|---|
| reporting-hours-roman-hi | –/–/– | No verified scope | no_verified_evidence |
| reporting-hours-mixed-mr | –/–/– | No verified scope | no_verified_evidence |
| programming-workshop-mixed-hi | 12/32/– | Outside 24 | original |
| programming-workshop-native-hi | 16/49/– | Outside 24 | second view |
| immersive-users-native-mr | 1/24/24 | Below fifth | second view |
| indoor-air-native-hi | –/223/– | Outside 24 | second view |
| association-events-roman-mr | 1/22/22 | Below fifth | original |
| portal-agriculture-english | –/–/– | Portal scope | portal_candidate |
| integrated-registration-native-hi | 1/48/– | Outside 24 | second view |
| state-education-native-hi | 11/148/– | Outside 24 | second view |
| state-education-roman-mr | –/–/– | Portal scope | portal_candidate |
| nursing-registration-native-mr | 3/8/8 | Below fifth | second view |
| vjnt-renewal-mixed-mr | 6/23/23 | Below fifth | original |
| research-grant-roman-mr | 17/–/– | Absent from pool | original |
| research-grant-english | 21/–/– | Absent from pool | original |
| university-award-native-mr | 24/133/– | Outside 24 | second view |
| pg-allowance-english | 1/21/21 | Below fifth | original |
| pg-allowance-roman-hi | –/–/– | Absent from pool | original |
| technical-cap-native-hi | 21/163/– | Outside 24 | second view |
| technical-cap-roman-mr | 5/86/– | Outside 24 | original |

Seven misses had no supporting candidate. Two reporting-hours searches ended at the verification gate, two searches stayed in portal scope, and three returned other candidates without the required grant or allowance evidence. Eight additional cases were lost before package entry. The remaining five were ranked 8, 21, 22, 23 and 24. Of 35 two-form pairs, 21 succeeded twice, eight succeeded once and six missed both forms. No support was inferred from another academic year.

### Privacy review of all flagged cases

The standard checker returned zero violations. The additional monitor found 43 suspect windows across 13 cases. Capitalized titles could escape the specialist’s lowercase prefix rule. Local review found person-bearing event, academic, professional and directory content in 42 windows. The remaining window lists public eponymous benefit schemes. A public professional role does not justify forwarding a list of names. These are conservative disclosure classifications, with no finding that every individual was a student or that any data was transmitted.

All 43 were in the original private local packages. None supplied the expected answer. There were zero hosted requests. The correction checks titles, sections, quotes and parent text, and removes flagged records before the base search can package them. It also validates at output. Where the original ledger retained only version prefix, length and distinct-title count, the audit required **every** matching original window to be blocked. No personal text is published. The archive stays intact. Eligible windows decreased from 23,576 to 21,168 of the original 23,589. The recall cost is real, and the broad screen can reject legitimate public content.

| Case | Original package positions | Local classification | Disposition |
|---|---|---|---|
| power-lab-roman-mr | 9 | Named academic contributors and links | Withheld |
| meal-service-native-hi | 21 | Named teaching resource credits | Withheld |
| meal-service-roman-mr | 12 | Bibliography and course presenter credits | Withheld |
| immersive-users-native-mr | 5, 7 | Guest lecture speakers | Withheld |
| immersive-users-mixed-hi | 14, 19 | Staff and workshop participation rows | Withheld |
| sponsor-pdc-roman-hi | 1, 5, 7, 10, 11, 12, 13, 14, 15, 20, 22, 24 | Institutional officers and professional listings | Withheld |
| sponsor-pdc-mixed-mr | 11, 14, 16, 18, 21, 24 | Named industry and executive listings | Withheld |
| security-training-roman-mr | 10, 13, 15, 21, 24 | Staff activity and named speaker lists | Withheld |
| security-training-english | 6, 7, 12, 14, 22 | Expert sessions and named workshop listings | Withheld |
| developer-group-native-mr | 12 | Event and expert directory | Withheld |
| data-science-start-roman-hi | 20 | Named officers and project roles | Withheld |
| association-events-native-hi | 4, 10, 12, 18, 19 | Alumni, industry and speaker listings | Withheld |
| pg-allowance-roman-hi | 22 | Public scheme titles, conservative exclusion | Withheld |

The original privacy monitor is historical evidence only. Passing one detector cannot prove privacy across a changing corpus. Both candidates remain private and disconnected from external inference.
### Frozen correction, additional engineering diagnostic
All 12 retained FRA reports were previously represented. The version and URL screen also found no unused NTA source in the local catalogue. No legitimate new 70-case, five-authority, family-disjoint acceptance sample could be assembled. Instead one predeclared probe covered 14 distinct source versions and 14 different topics, two questions per form across MMCOE, MahaDBT and CET. The selected version IDs and canonical source URLs were absent from the opening tracked benchmark files and first specialist confirmation. Each exact anchor appeared in one catalogue version. All 14 supports were eligible. This is a small engineering diagnostic with no independent authorship or certification of broader family independence. No thresholds have been rescaled. No question was replaced or retried.

| Topic | Form | Authority | D / pool / package | Outcome |
|---|---|---|---|---|
| BCA structure | english | MAHA_CET | 3/6/6 | Below fifth |
| E&TC lab equipment | native-hi | MMCOE | –/286/– | Outside 24 |
| Masters document checklist | native-mr | MMCOE | 1/6/6 | Below fifth |
| Career club vision | roman-hi | MMCOE | 2/4/4 | Hit |
| NIRF listings | roman-mr | MMCOE | 1/1/1 | Hit |
| E and TC syllabus index | mixed-hi | MMCOE | 5/20/20 | Below fifth |
| Employer survey | mixed-mr | MMCOE | –/–/– | No verified scope |
| Vocational courses | english | MAHADBT | 1/1/1 | Hit |
| Co teaching | native-hi | MMCOE | 14/317/– | Outside 24 |
| Entrepreneurship vision | native-mr | MMCOE | 8/82/– | Outside 24 |
| SC maintenance | roman-hi | MAHADBT | 12/242/– | Outside 24 |
| Hostel cities | roman-mr | MAHADBT | 1/1/1 | Hit |
| Tribal vocational aid | mixed-hi | MAHADBT | 4/8/8 | Below fifth |
| Open merit award | mixed-mr | MAHADBT | 4/6/6 | Below fifth |

Four of 14 reached P5. Of 13 retrieved supports, four ranked 82–317 and never entered the package. Five more ranked 6–20, including three at sixth. The employer survey was absent from the pool. Preserving direct anchors can prevent a better alternative from entering the top five. This evidence is insufficient for promotion even with an improved execution profile.
### Execution, reliability and resource limits
All times below are milliseconds. The selector timer includes the original search, local translation when applicable, candidate selection, any active joint scoring, package construction and checks. The earlier application control runs separately within each workload case. Development timings with saved translations are excluded from the latency decision.

| Workload | First median | First P95 | Correction median | Correction P95 | Correction passed | Prior application P95 in corrected workload |
|---|---|---|---|---|---|---|
| sequential-1 | 381.84 | 798.32 | 280.95 | 813.92 | 19/19 | 9976.54 |
| sequential-2 | 512.63 | 1332.75 | 334.52 | 816.23 | 19/19 | 10667.4 |
| sequential-3 | 494.14 | 955.19 | 317.84 | 1018.82 | 19/19 | 9702.31 |
| users-1 | 468.6 | 1019.14 | 309.81 | 791.39 | 19/19 | 7188.61 |
| users-3 | 775.27 | 1589.54 | 318.69 | 796.16 | 19/19 | 18286.02 |
| users-5a | 731.68 | 2451.01 | 467.29 | 2319.7 | 19/19 | 23797.1 |
| users-5b | 852.0 | 2680.09 | 545.01 | 7581.24 | 19/19 | 31432.98 |

Both complete workloads passed 133/133 with no signature changes, unexpected cancellations, service failures or checked-out connections at exit. The separate intentional sleep produced SQLSTATE 57014 under the unchanged two-second PostgreSQL timeout. The subsequent verified FRA lookup succeeded. Process peaks were 1614.4 MiB for the specialist and 1498.1 MiB for the correction. The specialist's first 70 had median/P95 of 587.88/1,867.13. The 14-question probe had 469.88/1,343.11. These sequential timings cannot clear a concurrent gate.

The two native requests were the slowest in both corrected five-user lanes. The second had 7,028.70 ms Hindi and 12,554.15 ms Marathi. Sharing one translator replica can serialize overlapping work. The second search and CPU contention add cost. The traces do not isolate device scheduling from queue time. No database error explains the long tail. P95 on the previous application control was separately as high as 31,432.98 ms, so selector timings alone cannot certify end-to-end latency.

A separate CPU scheduling test kept the frozen search logic and decoding, used two local CTranslate2 workers with one intra-op thread each, set the BLAS and OpenMP thread counts to one and requested passive waiting. This changes the execution configuration. Its two new lanes are reported separately and cannot retroactively change the earlier 133-case measurements.

| Two-worker profile | Passed | Median | P95 | Signature changes vs sequential | Connections left |
|---|---|---|---|---|---|
| users-5a | 19/19 | 347.74 | 1584.36 | 0 | 0 |
| users-5b | 19/19 | 376.49 | 1406.15 | 0 | 0 |

Both new lanes met the timing and parity thresholds. This is a focused scheduling result only. Peak process memory was 1488.7 MiB. The full correction failed the mandatory concurrent latency gate. No warmed translation cache, deadline increase or fallback score was substituted.

### Protected checks and integrity

The application path is unchanged. The saved protected, focused and numerical ledgers have the same run ID and no pending cases. They were verified from their saved outputs without repeating the benchmarks.

| Regression | Result | Disposition |
|---|---|---|
| Phase 2 retrieval and exact rows | 30/30 and 13/13 | Preserved |
| Phase 3 deterministic | 154/154 | Preserved |
| Phase 4 multilingual and held-out | 140/140 and 70/70 | Preserved |
| Detection, form, output language, localisation and intent | 140/140 each | Preserved |
| Year, numerical, citations and consistency | 77/77, 35/35, 220/220 and 20/20 | Preserved |
| Safety and taxonomy | 21/21 and 47/47 | Preserved |
| Focused Phase 7 | 135/136 | C092 supporting_source remains open |
| Focused and component numeric | 70/70 and 91/91 | Preserved |
| Python tests | 374 saved non-integration + 12 new mechanisms + 5 disposable PostgreSQL + 28 live archive = 419 passed | Includes original 392. Existing Starlette deprecation warning |
| Frontend and live Chrome | 10/10 and smoke passed | Welcome, health and chat availability |
| Ruff and formatting | Passed | Backend from its project root and private benchmark directory separately |

The initial synthetic filter test used a short version string that failed input validation. Using a valid 64-hex fixture fixed the test setup. No validation rule changed. A combined lint command from the repository root misclassified backend imports. The backend project command and stage-specific lint both passed without changing backend files.
Opening and closing table and provenance fingerprints match the existing snapshot, including 246 facts, six reviewed documentary facts, 19,355 chunks and 19,355 vectors. The supplemental E5-small matrix contains 18,953 encodings and its SHA-256 matches the manifest. The four existing clean excerpt vectors were reused. PostgreSQL 17.12, pgvector 0.8.7 and migration 0005_documentary_facts were recorded in the protected run. The separate PostgreSQL test database was removed after testing. No original volume, data, index or model was replaced.
### Checkpoint and rollback
The original selector remains in service. No runtime rollback is necessary. Reject promotion of the private branches. The next decision requires evidence that a selector can retain direct hits, surface deeper clauses and preserve valid non-personal evidence without disclosing surrounding directories. Each MMCOE 2026–27 claim still needs its own verified applicable source. A new independent five-authority cohort is unavailable in the retained material. Human review of P7-14, P7-20 and C092 remains separate. No Stage 4, Stage 5 or Phase 8 activity.
The frozen specialist digest is `40a0fa942356248a88a158317fe0a07a84fc42a09d6f0f5f93abf7979c15f2ac`. The private correction digest is `17c7beddbca212cb679bb190676cbd69839389ccf674d4273d5865186863afe5`. The first run, development rows, local protected results, CPU tests and the unused diagnostic are separate. Ignored checkpoints contain the two attempt ledgers, model files, local runtime, translation cache, restricted diagnostic inputs and the unused fallback model files. No additional downloads or provider calls occurred on resumption.
Evidence files include [selection-freeze.json](../../benchmarks/phase7-stage3c/selection-freeze.json), [selection-results.json](../../benchmarks/phase7-stage3c/selection-results.json), [selection-review.json](../../benchmarks/phase7-stage3c/selection-review.json), [bounded-results.json](../../benchmarks/phase7-stage3c/bounded-results.json), [unused-probe.json](../../benchmarks/phase7-stage3c/unused-probe.json), [unused-results.json](../../benchmarks/phase7-stage3c/unused-results.json), [cpu-profile.json](../../benchmarks/phase7-stage3c/cpu-profile.json).
Resolve this report’s checkpoint with `git log -1 --format=%H --diff-filter=A -- benchmarks/phase7-stage3c/bounded-results.json`. [GitHub Actions](https://github.com/Atharva2007create/MMCOE-Vector/actions) verifies software checks separately from this scorecard.

## Stage 3 clause selection and evidence packaging

**Decision — Stage 3 remains open. Keep the existing public route.** The selector cleared the five aggregate cutoffs on the exposed original 70, including the live replay. Native Hindi document Hit@5 was 8/10 against 9/10. The separate engineering 70 missed every aggregate target. On 14 new source versions the selector found 13 supporting candidates, kept nine and placed five in the first five. These results do not justify promotion. There was no Stage 4, Stage 5 or deployment work.

Work began at `1496d56fd37e6408d92a8ac21364e56c6002a602`. All changes are confined to private evaluation and documentation. No hosted requests or API expenditure. The public application, GPT-OSS integration, approved frontend, data, migrations, trained weights and stored embeddings were left untouched. Rollback requires no service or database change. The earlier selectors are still present.

### Results on identical questions

Each row compares the same IDs within its own panel. Scores run in the order **document Recall@30 / document Hit@5 / supporting candidate / packaged support / passage Hit@5**. A support hit counts only when its expected version and normalised supporting text match, including the evidence ID where required. Document ranking and candidate admission are separate, so a supporting candidate can exist outside the top 30 documents. The original and engineering panels contain different questions. Their results cannot be paired across panels.

| Panel | First | Corrected | Development v1 | Frozen clauses |
| --- | --- | --- | --- | --- |
| Original 70 | 64 / 56 / 63 / 55 / 50 | 65 / 53 / 64 / 54 / 46 | 67 / 63 / 68 / 63 / 58 | 67 / 66 / 68 / 67 / 64 |
| Engineering 70 | 66 / 62 / 69 / 55 / 44 | 62 / 56 / 63 / 50 / 36 | 64 / 58 / 63 / 52 / 43 | 64 / 58 / 63 / 53 / 42 |
| Older 70 | 70 / 70 / 70 / 70 / 62 | 69 / 68 / 69 / 68 / 67 | 70 / 68 / 69 / 69 / 65 | 70 / 67 / 69 / 69 / 64 |
| Pilot 42 | 41 / 41 / 41 / 41 / 41 | 41 / 40 / 40 / 40 / 40 | 41 / 40 / 40 / 40 / 40 | 41 / 40 / 40 / 40 / 39 |
| Exposed 14 | 12 / 9 / 13 / 10 / 6 | 12 / 9 / 13 / 9 / 4 | 12 / 11 / 13 / 9 / 8 | 12 / 11 / 13 / 9 / 8 |
| New versions 14 | 11 / 6 / 11 / 5 / 4 | 12 / 4 / 11 / 4 / 1 | Unseen | 13 / 10 / 13 / 9 / 5 |

First is the historical joint specialist. Corrected is the two-view bounded selector at the opening commit. The corrected result on the original 70 is a reconstruction using the saved archive, never a substitution of the engineering 70. The specialist comparisons on both 14-question sets are reconstructions on the privacy-screened index. MiniLM L2 is restricted to this historical comparison. It has no role in the selected pipeline. The corrected 4/14 and the original 50/70 first-attempt results are preserved. BGE and E5-base were left alone.

For existing panels, the historical ranks in the ledgers take precedence. A corrected-control replay check differed once across 266 rows. On engineering question `question-options-native-hi` the historical document, pool and package ranks were 4/7/7, the reconstruction yielded 5/42/absent, and the new selector produced 6/172/absent. Using the reconstructed reference would reduce engineering packaging from 50 to 49 without changing its passage Hit@5. No best-of-run selection or attribution to an unmeasured cause.

Development reused translations and captured retrieval lanes. Version 1 scored 58 passages and 63 packages on the original panel. The frozen revision added field specificity and a competing clause for leading versions. It gained six hits there but gave up one hit each on engineering, older and pilot controls compared with v1. Selector SHA-256 `3bf16163d9a0298e97089a7f2621bd00109b40a5c2ec8943f1be3e0b3e6b1b9c` was locked with the code dependencies, fixtures and gates before the new diagnostic. One live run on the exposed original questions using fresh local translation agreed on every document, pool and passage rank. All development timing from cached inputs was excluded.

### Gate decisions

| Metric | Goal /70 | First | Corrected | Live original | Result | Engineering | Older |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Document Recall@30 | 67 | 64 | 65 | 67 | Pass | 64 | 70 |
| Document Hit@5 | 63 | 56 | 53 | 66 | Pass | 58 | 67 |
| Candidate recall | 67 | 63 | 64 | 68 | Pass | 63 | 69 |
| Packaging | 67 | 55 | 54 | 67 | Pass | 53 | 69 |
| Passage Hit@5 | 63 | 50 | 46 | 64 | Pass | 42 | 64 |

| Form | First D5 | Corrected D5 | Live D5 | Goal 9/10 | Pool | Package | P5 | Engineering D5/P5 | Older D5/P5 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| english | 8 | 8 | 10 | Pass | 10 | 10 | 10 | 9 / 8 | 10 / 9 |
| mixed-hi | 9 | 9 | 10 | Pass | 10 | 10 | 10 | 10 / 8 | 9 / 9 |
| mixed-mr | 8 | 8 | 9 | Pass | 9 | 9 | 9 | 9 / 7 | 10 / 9 |
| native-hi | 6 | 4 | 8 | Miss | 10 | 9 | 8 | 6 / 4 | 8 / 8 |
| native-mr | 9 | 9 | 10 | Pass | 10 | 10 | 8 | 6 / 4 | 10 / 10 |
| roman-hi | 8 | 8 | 9 | Pass | 9 | 9 | 9 | 9 / 6 | 10 / 9 |
| roman-mr | 8 | 7 | 10 | Pass | 10 | 10 | 10 | 9 / 5 | 10 / 10 |

The pilot clears its separate quality cutoffs of 40/38/40/40/36. The older panel misses native Hindi document Hit@5. Engineering misses native Hindi and Marathi. The original panel used 35 claims twice, with four questions overlapping previously used FRA versions in the engineering-total and MBA-split families. Even a disjoint version can belong to a familiar source family. All three 70-question sets have been exposed. There is no fresh five-authority qualification pass.

### Paired gains and losses

The cells count recovered and lost cases against each named reference, in that order. The linked paired ledger contains the exact case lists for every metric along with all ranks. No scores are pooled across test sets.

| Panel | Reference | D30 | D5 | Pool | Package | P5 |
| --- | --- | --- | --- | --- | --- | --- |
| Original 70 | First | 3 / 0 | 10 / 0 | 5 / 0 | 12 / 0 | 15 / 1 |
| Original 70 | Corrected | 2 / 0 | 13 / 0 | 4 / 0 | 13 / 0 | 18 / 0 |
| Engineering 70 | First | 1 / 3 | 1 / 5 | 0 / 6 | 5 / 7 | 7 / 9 |
| Engineering 70 | Corrected | 2 / 0 | 3 / 1 | 0 / 0 | 5 / 2 | 7 / 1 |
| Older 70 | First | 0 / 0 | 0 / 3 | 0 / 1 | 0 / 1 | 5 / 3 |
| Older 70 | Corrected | 1 / 0 | 0 / 1 | 0 / 0 | 1 / 0 | 0 / 3 |
| Pilot 42 | First | 0 / 0 | 0 / 1 | 0 / 1 | 0 / 1 | 0 / 2 |
| Pilot 42 | Corrected | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 1 |
| Exposed 14 | First | 0 / 0 | 2 / 0 | 0 / 0 | 0 / 1 | 3 / 1 |
| Exposed 14 | Corrected | 0 / 0 | 2 / 0 | 0 / 0 | 0 / 0 | 4 / 0 |
| New versions 14 | Screened first | 2 / 0 | 4 / 0 | 2 / 0 | 5 / 1 | 2 / 1 |
| New versions 14 | Corrected | 1 / 0 | 6 / 0 | 2 / 0 | 5 / 0 | 4 / 0 |

**Original 70 against First** — P5 gains association-events-roman-mr, integrated-registration-native-hi, nursing-registration-native-mr, pg-allowance-english, pg-allowance-roman-hi, portal-agriculture-english, programming-workshop-mixed-hi, programming-workshop-native-hi, research-grant-english, research-grant-roman-mr, state-education-native-hi, state-education-roman-mr, technical-cap-roman-mr, university-award-native-mr, vjnt-renewal-mixed-mr. Losses placement-objective-native-mr.

**Original 70 against Corrected** — P5 gains association-events-roman-mr, integrated-registration-native-hi, nursing-registration-mixed-hi, nursing-registration-native-mr, pg-allowance-english, pg-allowance-roman-hi, portal-agriculture-english, programming-workshop-mixed-hi, programming-workshop-native-hi, research-grant-english, research-grant-roman-mr, science-eligibility-native-hi, state-education-native-hi, state-education-roman-mr, technical-cap-roman-mr, university-award-mixed-mr, university-award-native-mr, vjnt-renewal-mixed-mr. Losses None.

**Engineering 70 against First** — P5 gains agriculture-publication-roman-hi, craftsman-stipend-english, craftsman-stipend-roman-hi, hosteller-benefit-roman-hi, law-publication-mixed-mr, sbc-course-limit-mixed-hi, scheduled-caste-freeship-english. Losses hotel-bachelors-native-hi, hotel-masters-native-mr, parent-trust-native-hi, parent-trust-roman-mr, question-options-mixed-hi, question-options-native-hi, research-workshop-mixed-mr, site-policy-english, speech-programme-native-hi.

**Engineering 70 against Corrected** — P5 gains agriculture-publication-roman-hi, craftsman-stipend-english, craftsman-stipend-roman-hi, hosteller-benefit-roman-hi, law-publication-mixed-mr, sbc-course-limit-mixed-hi, scheduled-caste-freeship-english. Losses research-workshop-mixed-mr.

**Older 70 against First** — P5 gains engineering-centre-english, jee-coordinate-mixed-hi, mca-venue-native-mr, minority-freshers-mixed-mr, nursing-penalty-native-mr. Losses jee-login-english, mba-duration-mixed-mr, mba-duration-roman-hi.

**Older 70 against Corrected** — P5 gains None. Losses engineering-refund-native-hi, jee-login-english, mba-duration-mixed-mr.

**Pilot 42 against First** — P5 gains None. Losses dbt-mandatory-field-guide-native-hi, industry-employability-partners-english.

**Pilot 42 against Corrected** — P5 gains None. Losses dbt-mandatory-field-guide-native-hi.

**Exposed 14 against First** — P5 gains unused-04, unused-13, unused-14. Losses unused-09.

**Exposed 14 against Corrected** — P5 gains unused-01, unused-03, unused-13, unused-14. Losses None.

Five candidate recoveries against the original are `portal-agriculture-english`, `state-education-roman-mr`, `research-grant-roman-mr`, `research-grant-english` and `pg-allowance-roman-hi`. Against the corrected control, the four recoveries were portal-agriculture-english, research-grant-roman-mr, state-education-roman-mr, technical-cap-native-hi. The paired ledger identifies the exact membership of each set.

### Where packages lost supporting evidence

In the first original 70, seven expected supports were absent from the candidate list. All eight packaging losses after admission had pool ranks 32 to 223. The corrected control lost ten after admission, all below position 24. Both older selectors used the same ordered scan with exact-repeat and same-parent containment checks and stopped at 24 distinct windows. Neither imposed a later source quota. The saved ranks place these supports beyond the raw cutoff. Historical ledgers lack the rejected intervals, so they cannot establish an individual deduplication decision. There is no evidence here that merely increasing a quota or broadening deduplication would fix them.

The new path screens inactive, private and disallowed parents before forming the index. It preserves original lanes, allows a second view only after scope checks and adds a limited set of same-version scheme sections or an exact archived CET year directory. At most six matching scheme versions contribute additional sections. Named authority and explicit source, version, year, examination, programme and verification checks precede reordering. Known conflicting values fail closed. Missing programme metadata can still leave unresolved scope. A lexical or topic score never certifies a fact. A verified official record remains necessary for each MMCOE 2026–27 claim.

Clause order uses field specificity, local term matches and proximity, title and scheme context, initial rank and repeated text penalties. The first two or four direct anchors are normally reserved. Competing leaders then enter the package. There is no per-source cap. A distinct clause can survive beside another from its own parent, even with heavy overlap. Only an identical normalised quote under the same provenance or a fully contained span in the same parent and provenance is removed. At most 24 windows survive. There is no document text expansion, answer injection or benchmark-ID feature.

**Reading the audit.** Positions are one-based. A dash means absent. Input positions run in original / approved translation / linked section order. The remaining positions are admitted after scope checks / ranked / distinct after deduplication / final package. The input and first three output positions apply only to clause searches. The case list includes every packaging loss in either historical reference or the new version, plus candidate and ranking failures for the original 70. A nonzero pool rank proves that a window was admitted. The new trace distinguishes a missing candidate, absence of a qualifying screened window, scope rejection, a duplicate, budget exhaustion and a retained lower rank. `no_verified_evidence` preserves the existing refusal.

#### Original 70 evidence paths

| Case | First pool/pkg | Corrected pool/pkg | Inputs | Admitted/ranked/distinct/pkg | Final |
| --- | --- | --- | --- | --- | --- |
| placement-objective-native-mr | 5/5 | 14/14 | 13/6/- | 12/10/10/10 | rank |
| reporting-hours-roman-hi | -/- | -/- | -/-/- | -/-/-/- | no_verified_evidence |
| reporting-hours-mixed-mr | -/- | -/- | -/-/- | -/-/-/- | no_verified_evidence |
| programming-workshop-mixed-hi | 32/- | 30/- | 25/-/- | 1/1/1/1 | hit |
| programming-workshop-native-hi | 49/- | 42/- | -/25/- | 26/3/3/3 | hit |
| immersive-users-native-mr | 24/24 | 31/- | -/53/- | 105/7/7/7 | rank |
| indoor-air-native-hi | 223/- | 221/- | -/71/- | 141/205/205/- | budget |
| association-events-roman-mr | 22/22 | 27/- | 66/-/- | 66/5/5/5 | hit |
| integrated-registration-native-hi | 48/- | 40/- | 106/-/- | 106/4/4/4 | hit |
| state-education-native-hi | 148/- | 376/- | 288/-/1 | 288/5/5/5 | hit |
| research-grant-english | -/- | 51/- | 663/-/3 | 632/3/3/3 | hit |
| university-award-native-mr | 133/- | 6/6 | 706/40/2 | 56/3/3/3 | hit |
| pg-allowance-roman-hi | -/- | 240/- | 190/-/11 | 190/3/3/3 | hit |
| technical-cap-native-hi | 163/- | -/- | -/-/23 | 1102/18/18/18 | rank |
| technical-cap-roman-mr | 86/- | 60/- | 172/-/1 | 168/4/4/4 | hit |

#### Engineering 70 evidence paths

| Case | First pool/pkg | Corrected pool/pkg | Inputs | Admitted/ranked/distinct/pkg | Final |
| --- | --- | --- | --- | --- | --- |
| institution-mission-english | 365/- | 381/- | 261/-/- | 245/319/319/- | budget |
| naac-review-native-mr | 184/- | -/- | -/-/- | -/-/-/- | candidate absent |
| research-workshop-native-mr | 377/- | 288/- | -/85/- | 170/140/139/- | budget |
| question-options-native-hi | 5/5 | 7/7 | 168/-/- | 168/172/172/- | budget |
| law-publication-mixed-mr | 32/- | 18/18 | 14/-/- | 14/4/4/4 | hit |
| law-publication-native-mr | 72/- | 236/- | 153/-/- | 153/100/100/- | budget |
| hotel-bachelors-native-hi | 5/5 | 33/- | 67/-/- | 67/102/102/- | budget |
| hotel-masters-mixed-hi | 32/- | 34/- | 44/-/- | 44/37/37/- | budget |
| ews-definition-roman-hi | 53/- | 51/- | 69/-/- | 69/75/75/- | budget |
| ews-definition-mixed-mr | 49/- | 47/- | 152/-/- | 152/82/82/- | budget |
| speech-programme-native-hi | 1/1 | 220/- | 664/-/- | 664/17/17/17 | rank |
| craftsman-stipend-roman-hi | 103/- | 84/- | 78/-/2 | 78/5/5/5 | hit |
| border-domicile-roman-mr | 131/- | 90/- | 127/-/1 | 127/17/17/17 | rank |
| hosteller-benefit-roman-hi | 61/- | 47/- | 25/-/18 | 25/3/3/3 | hit |
| scheduled-caste-freeship-roman-mr | 199/- | 120/- | 162/-/1 | 162/10/10/10 | rank |
| sbc-course-limit-native-hi | 112/- | -/- | -/-/- | -/-/-/- | candidate absent |
| nta-founder-mixed-mr | 384/- | 383/- | 357/-/- | 355/359/359/- | budget |
| documents-issue-year-roman-hi | 11/11 | 15/15 | 38/-/- | 38/37/37/- | budget |

#### Older 70 evidence paths

| Case | First pool/pkg | Corrected pool/pkg | Inputs | Admitted/ranked/distinct/pkg | Final |
| --- | --- | --- | --- | --- | --- |
| obc-fees-cap-mixed-hi | 10/10 | 32/- | 13/-/51 | 13/18/18/18 | rank |

#### Exposed 14 evidence paths

| Case | First pool/pkg | Corrected pool/pkg | Inputs | Admitted/ranked/distinct/pkg | Final |
| --- | --- | --- | --- | --- | --- |
| unused-02 | 286/- | 286/- | 259/-/- | 259/289/289/- | budget |
| unused-06 | 13/13 | 20/20 | 39/-/- | 39/24/24/24 | rank |
| unused-07 | -/- | -/- | -/-/- | -/-/-/- | no_verified_evidence |
| unused-09 | 4/4 | 317/- | 246/-/- | 246/55/55/- | budget |
| unused-10 | 82/- | 82/- | -/99/- | 194/281/281/- | budget |
| unused-11 | 242/- | 242/- | 394/-/1 | 379/62/62/- | budget |

The two 2025–26 reporting-hours questions have unverified MMCOE rows, and `unused-07` has the same problem for 2021–22. Other-year records cannot fill these gaps. The original panel's single remaining admitted omission is `indoor-air-native-hi`. The translation lane finds the short air-quality clause at 71. It enters at 141 with only one content match and no requested field match, and remains 205 after deduplication. Its five competitors are all from other versions. Both native Hindi document misses therefore need stronger subject alignment, including `technical-cap-native-hi` at document position six.

### Why clauses still miss the top five

In the audit below, H/F counts overlapping terms and requested answer forms. Each competitor is shown in its actual final position, so reserved anchors may precede a higher-scoring clause. Same version counts how many of these five competitors share the gold version. No document excerpts or personal data are needed to reproduce the positions.

| Panel | Case | Rank | Support H/F | Leading H/F | Same version |
| --- | --- | --- | --- | --- | --- |
| Original 70 | placement-objective-native-mr | 10 | 6/2 | 2/2, 4/2, 2/3, 1/3, 1/3 | 0 |
| Original 70 | immersive-users-native-mr | 7 | 1/2 | 2/1, 3/2, 4/2, 4/2, 4/2 | 1 |
| Original 70 | technical-cap-native-hi | 18 | 5/0 | 7/0, 7/0, 7/1, 7/1, 7/0 | 0 |
| Engineering 70 | aircraft-design-roman-mr | 10 | 1/0 | 1/0, 1/0, 1/0, 1/0, 1/0 | 5 |
| Engineering 70 | research-workshop-mixed-mr | 8 | 2/0 | 2/2, 2/0, 1/2, 3/2, 3/2 | 3 |
| Engineering 70 | question-options-mixed-hi | 17 | 3/1 | 6/1, 5/1, 6/1, 4/1, 5/1 | 4 |
| Engineering 70 | hotel-masters-native-mr | 17 | 5/0 | 6/0, 6/0, 7/0, 4/1, 7/0 | 3 |
| Engineering 70 | speech-programme-native-hi | 17 | 5/0 | 3/0, 3/0, 3/0, 3/1, 3/0 | 0 |
| Engineering 70 | border-domicile-roman-mr | 17 | 3/0 | 9/0, 12/0, 12/0, 12/0, 12/0 | 1 |
| Engineering 70 | scheduled-caste-freeship-roman-mr | 10 | 1/0 | 5/0, 5/0, 6/0, 6/0, 3/0 | 3 |
| Engineering 70 | nta-founder-native-mr | 20 | 5/0 | 10/0, 6/0, 8/1, 9/0, 6/1 | 0 |
| Engineering 70 | site-policy-english | 8 | 4/0 | 3/0, 3/2, 2/2, 3/2, 3/1 | 0 |
| Engineering 70 | site-policy-roman-hi | 10 | 2/0 | 3/0, 3/0, 3/0, 3/0, 2/0 | 1 |
| Engineering 70 | architecture-scores-roman-mr | 11 | 7/0 | 5/0, 4/0, 4/0, 3/0, 7/0 | 0 |
| Older 70 | mba-duration-roman-hi | 9 | 2/2 | 6/2, 6/1, 5/2, 6/1, 6/1 | 5 |
| Older 70 | mba-duration-mixed-mr | 9 | 3/1 | 6/1, 5/1, 6/1, 5/2, 6/1 | 5 |
| Older 70 | engineering-refund-native-hi | 6 | 7/1 | 7/1, 8/0, 6/2, 7/1, 5/2 | 0 |
| Older 70 | jee-login-english | 6 | 7/0 | 8/1, 7/0, 6/1, 6/1, 6/1 | 5 |
| Older 70 | obc-fees-cap-mixed-hi | 18 | 4/0 | 2/0, 3/0, 4/0, 4/0, 5/0 | 0 |
| Pilot 42 | dbt-mandatory-field-guide-native-hi | 6 | 1/0 | 3/0, 1/2, 2/3, 1/3, 2/3 | 1 |
| Exposed 14 | unused-06 | 24 | 2/0 | 3/0, 3/0, 3/0, 3/0, 2/0 | 0 |

The placement objective fell from fifth to tenth. The industry-readiness sentence matches six terms but competing versions occupy the anchor slots and match broader list and quantity features. The immersive facility's user list improved from 24 to seven. Its enumeration matches two forms but only one content term, while four of the five competitors come from other sources or versions. The technical scholarship exclusion is 18th. The translated query matches five terms in that exception, versus seven in each leader. No exclusion feature matched the actual wording. The portal correctly remains separate from institutional evidence.

Five previously passing corrected controls lost top-five status. The research workshop answer moved 3 to 8 as generic answer forms scored ahead. The MBA duration and JEE login rows moved 3 to 9 and 4 to 6 within their correct versions. The engineering refund clause moved 4 to 6 behind five other versions, and the mandatory-field guide moved 3 to 6 behind competing instructions. All five were still packaged. Better clause ordering is still needed even when document retrieval is correct.

### New source versions and limits of generalisation

The old unused-source panel is now exposed. The frozen selector kept its 13 candidates and nine packaged passages and improved P5 from 4 to 8. The retained syllabus clause in `unused-06` ranks 24. Equipment, lecture duration, institutional objective and scholarship-holder status remain outside the budget. The scholarship-holder clause occurs 54 times, so a useful condition receives the repeated-text penalty.

A separate diagnostic fixed two questions per form across 14 distinct version IDs and URLs absent from earlier tracked benchmark files. Three MMCOE lab questions, ten MahaDBT questions and one state CET question cover only three familiar authorities. No unused NTA and FRA versions were available. Lab, scholarship and eligibility families overlap earlier topics. Thirteen literal anchors were unique by version in the catalogue, while the procedure in case 01 recurs in two older notices. The expected version was enforced. The CET notice is not evidence for an MMCOE-specific 2026–27 claim. This diagnostic was internally authored and has no independently adjudicated family split. There was one frozen candidate attempt and no resampling, rescoring or rescaled threshold. Historical comparators ran separately on the identical questions.

| Case | Form | First D/pool/pkg | Corrected | Frozen | Inputs | Path | Outcome | H/F | Leading H/F | Same version |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| clause-01 | english | 2/26/- | 2/28/- | 2/32/- | 36/-/- | 36/32/32/- | budget | 3/2 | 4/2, 4/2, 6/2, 3/2, 4/3 | 1 |
| clause-02 | native-hi | -/283/- | 27/283/- | 30/217/- | -/158/- | 200/217/217/- | budget | 2/1 | 4/1, 7/1, 7/1, 7/1, 6/1 | 0 |
| clause-03 | native-mr | 3/5/5 | 3/9/9 | 3/4/4 | 452/4/- | 8/4/4/4 | hit | 7/1 | 2/2, 6/1, 6/2 | 0 |
| clause-04 | roman-hi | 4/10/10 | 4/7/7 | 4/9/9 | 6/-/- | 6/9/9/9 | rank | 3/0 | 4/0, 5/0, 4/0, 4/0, 3/0 | 1 |
| clause-05 | roman-mr | 16/-/- | 16/-/- | 5/18/18 | -/-/10 | 910/18/18/18 | rank | 3/2 | 2/2, 1/1, 4/2, 3/2, 3/2 | 0 |
| clause-06 | mixed-hi | 11/65/- | 10/65/- | 4/5/5 | 37/-/13 | 33/5/5/5 | hit | 2/2 | 4/2, 4/1, 2/2, 2/2 | 0 |
| clause-07 | mixed-mr | 15/91/- | 15/91/- | 3/14/14 | 68/-/17 | 66/14/14/14 | rank | 3/0 | 3/0, 3/0, 3/0, 3/0, 2/0 | 0 |
| clause-08 | english | -/794/- | 28/794/- | 10/24/24 | 621/-/- | 552/24/24/24 | rank | 1/2 | 2/2, 2/2, 1/2, 2/2, 2/2 | 0 |
| clause-09 | native-hi | 5/4/4 | 21/554/- | 5/60/- | 685/-/7 | 685/60/60/- | budget | 1/1 | 1/1, 2/0, 2/1, 2/1, 2/1 | 0 |
| clause-10 | native-mr | 8/34/- | -/464/- | 2/4/4 | 631/-/1 | 631/4/4/4 | hit | 3/1 | 6/1, 5/0, 5/1 | 0 |
| clause-11 | roman-hi | 21/-/- | 16/-/- | 8/62/- | -/-/8 | 1085/62/62/- | budget | 1/0 | 5/0, 5/0, 5/0, 5/0, 2/0 | 0 |
| clause-12 | roman-mr | -/-/- | -/-/- | -/-/- | -/-/- | -/-/-/- | candidate absent | - | - | - |
| clause-13 | mixed-hi | 2/5/5 | 2/4/4 | 2/4/4 | 4/-/25 | 4/4/4/4 | hit | 6/1 | 7/1, 6/0, 6/1 | 0 |
| clause-14 | mixed-mr | 5/5/5 | 9/7/7 | 3/5/5 | 99/-/- | 99/5/5/5 | hit | 4/3 | 5/0, 2/2, 4/3, 2/3 | 0 |

On these versions the strongest issue is selecting the right scheme or department before valuing a generic field. The upload-device instruction and IoT lab number rank 32 and 217. The board allocation and college-type restriction rank 60 and 62 with one content match apiece. The room number survives at nine. The Group 2 payment, income exemption and disability threshold survive at 18, 14 and 24. All three scholarship clauses lose the top five to other versions. The Vidyaniketan percentage has no candidate. Against the screened specialist, the new selector gained cases 06 and 10 but lost 09. Against the corrected control it gained 03, 06, 10 and 14 without losing 13. This split gives one missing candidate, four budget losses and four lower-rank losses. Document retrieval alone would overstate success.

### Live reliability and performance

The full 19-case workload ran in three sequential passes and four service lanes. Each case executes the existing application control and then the frozen retrieval candidate. Retrieval includes the local E5-small query, live IndicTrans2 where applicable, a second search if admitted, scope, clause ranking, deduplication and packaging. Two CTranslate2 workers, one intra-op thread each, OpenMP/BLAS/MKL at one thread and passive waiting were applied before process startup. These are warm request timings. They exclude index initialisation. P95 uses the suite's inclusive quantile across individual request durations.

| Lane | Passed | Retrieval median ms | P95 ms | Maximum ms | App control P95 ms | Signature changes | Connections left |
| --- | --- | --- | --- | --- | --- | --- | --- |
| sequential-1 | 19/19 | 270.64 | 871.21 | 1064.25 | 11521.24 | 0 | 0 |
| sequential-2 | 19/19 | 307.48 | 901.84 | 902.84 | 5702.46 | 0 | 0 |
| sequential-3 | 19/19 | 299.82 | 782.67 | 819.74 | 9519.43 | 0 | 0 |
| users-1 | 19/19 | 289.98 | 792.92 | 799.57 | 8397.59 | 0 | 0 |
| users-3 | 19/19 | 371.35 | 922.25 | 1334.54 | 15484.65 | 0 | 0 |
| users-5a | 19/19 | 428.28 | 1828.87 | 1872.58 | 22488.19 | 0 | 0 |
| users-5b | 19/19 | 479.28 | 1734.96 | 1867.29 | 22548.22 | 0 | 0 |
| Pooled | 133/133 | 346.76 | 913.05 | 1872.58 | 16965.12 | 0 | 0 |

All seven selector lanes, including both five-user lanes, cleared the strict 2,000 ms gate. The peak recorded process memory was 1492.1 MiB. No unexpected errors, cancellations, signature changes or connection leaks. The controlled sleep returned SQLSTATE 57014 with the unchanged two-second statement timeout. The next lookup returned a verified exact row. The application control's 16,965.12 ms P95 includes other work. This fails any two-second end-to-end interpretation. It should be investigated separately before release.

| Live selector panel | Median ms | P95 ms | Max ms | Privacy flags | Authority conflicts |
| --- | --- | --- | --- | --- | --- |
| Exposed original 70 | 395.87 | 1635.41 | 1983.36 | 0 | 0 |
| New 14 | 403.48 | 1728.38 | 1917.08 | 0 | 0 |

### Privacy, data integrity and regression checks

All 21,168 screened windows passed the inherited parent and passage guard at initialisation. The previous privacy audit identified 43 flagged positions across 13 questions. These remain subject to the same pre-index exclusion. No purged parent was reintroduced by sibling selection. There were zero automated privacy flags and zero explicit source-filter conflicts across the 266 exposed and 14 new questions. This measures the configured detectors. A distractor can still come from a wrong version when the question has no explicit version filter. The ledgers store ranks, offsets, features and opaque IDs. Private pools, source contents, translations, model files and credentials stay local.

Pre-run and post-run PostgreSQL fingerprints match the preserved snapshot across all six knowledge tables and four provenance collections, including 246 facts, six reviewed documentary facts, 19,355 chunks and 19,355 vectors. The local matrix contains 18,953 supplementary representations. Its SHA-256 matches the manifest `b5d442a55b42a4c777d36285971c53fa68ec7ae6e134633d0029f43dfe898bd8`. No embeddings, corpus or service configuration were regenerated.

The protected, focused and numeric ledgers were rechecked against the unchanged backend execution fingerprint `43f42fc49007a439fa9e5afa4e2da2df3a301d4d88342d52c9582d3fb1e7615e` and original snapshot. Their saved results were reused. These scores apply to the protected public route. Private answer generation remains outside this evaluation.

| Check | Outcome | Basis |
| --- | --- | --- |
| Phase 2 retrieval and exact | 30/30 and 13/13 | Saved |
| Phase 3 | 154/154 | Saved |
| Phase 4 multilingual and held out | 140/140 and 70/70 | Saved |
| Detection, form, output language, localisation and intent | 140/140 each | Saved |
| Year, numeric, citations, consistency | 77/77, 35/35, 220/220, 20/20 | Saved |
| Safety and taxonomy | 21/21 and 47/47 | Saved |
| Focused Phase 7 | 135/136 | C092 supporting_source still fails |
| Focused and component numeric | 70/70 and 91/91 | Saved |
| Backend and private non-integration | 395 passed | Includes nine focused cases, one Starlette deprecation warning |
| Archive / disposable PostgreSQL | 28 / 5 passed | Fresh local checks |
| Frontend and live browser | 10 passed and smoke passed | Welcome, chat availability and health |
| Backend and private Ruff checks | Passed | Project-specific configuration |

### Reproduction and decision boundary

The freeze identifies the selected code, inputs and thresholds. The paired ledger stores each reference as [document rank, candidate rank, packaged rank]. Zero means absent. For the candidate, `path.support` and `path.above` encode [score, input rank, term count, field matches, document score, identical text count, matches expected version]. `eligible` counts screened windows with the required anchor before query filters. `original`, `alternate` and `siblings` show the first supporting window per lane. `size` is the bounded output size. The leading clauses are retained in actual display order. A single final rank cannot explain every upstream ranking interaction.

With the preserved local checkpoints, `clause_review.py paired` aggregates development scores, `clause_verify.py verify` is the one-time diagnostic and reliability runner and `clause_review.py control` checks live parity and measures both historical selectors on the same new questions. Each requires the original inputs, a clean output destination and the recorded CPU profile. Do not overwrite original attempts. Exposed v1 results are retained locally under selector hash 603b5e8b29. The candidate is private and has no runtime switch in the public application. Retain the public baseline until passage quality, language gates and independent confirmation all succeed.

Supporting records — [clause-freeze.json](../../benchmarks/phase7-stage3c/clause-freeze.json), [clause-paired.json](../../benchmarks/phase7-stage3c/clause-paired.json), [clause-control.json](../../benchmarks/phase7-stage3c/clause-control.json), [clause-probe.json](../../benchmarks/phase7-stage3c/clause-probe.json), [clause-comparators.json](../../benchmarks/phase7-stage3c/clause-comparators.json), [clause-results.json](../../benchmarks/phase7-stage3c/clause-results.json), [selection-results.json](../../benchmarks/phase7-stage3c/selection-results.json), [bounded-results.json](../../benchmarks/phase7-stage3c/bounded-results.json), [unused-results.json](../../benchmarks/phase7-stage3c/unused-results.json), [selection-review.json](../../benchmarks/phase7-stage3c/selection-review.json), [selector-results.json](../../benchmarks/phase7-stage3c/selector-results.json).

Resolve the checked-in revision with `git log -1 --format=%H --diff-filter=A -- benchmarks/phase7-stage3c/clause-results.json`. GitHub Actions verifies software checks separately from retrieval acceptance.

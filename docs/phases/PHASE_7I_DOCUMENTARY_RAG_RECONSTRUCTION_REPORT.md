# Phase 7I documentary RAG reconstruction

**Classification C. Phase 7 is partially complete.** The parallel documentary route is implemented and exercised. The established documentary route remains the default because candidate gains on a bounded sample did not establish reliable claim support or production superiority. The original acceptance criteria and frozen labels remain in force.

## Implementation and selection

- `DOCUMENTARY_RAG=baseline` remains the default. `shadow` runs the parallel candidate and verifier path for eligible institutional questions and preserves the baseline reply. `parallel` exercises the candidate configuration end to end. It leaves the structured numerical path, year and programme checks, official-source constraints, and frontend unchanged.
- The parallel route fuses original-query hybrid, canonical-query hybrid and scoped keyword lanes. A candidate identity includes official version, chunk, page, section, table and row. The source excerpt uses offsets into the original archive text. Complete table rows stay intact. Qualifying context is bounded to the same parent chunk and checked for disclosure and embedded instructions.
- Locator requests use official title, section and URL metadata. Substantive requests in the parallel route require an applicable institutional predicate and a directly supporting original passage. The verifier carries scope and local exceptions, preserves conflict status and abstains when no supported claim is selected. It covers defined institutional predicates and document locators. Substantive claim support across arbitrary institutional topics remains unverified.
- A read-time guard filters recognisable individual internship, applicant and faculty-attribute rows from both documentary paths. Original records are retained for integrity. This guard targets observed formats and does not establish blanket privacy coverage of every retained extract.
- The production embedding remains the pinned multilingual E5-small ONNX INT8 mean-pooled 384-dimensional model. Production retrieval keeps the original PostgreSQL lexical and vector index and deterministic normalisation. Metadata-enriched child passages and the alternate multilingual MiniLM bi-encoder were evaluated on a separate index. No stored embedding was regenerated. A direct anonymous artifact request for the proposed IndicTrans2 checkpoint returned HTTP 401. Original and deterministic canonical query lanes provided the measured multilingual comparison. [E5 model](https://huggingface.co/intfloat/multilingual-e5-small) · [MiniLM model](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2/tree/e8f8c211226b894fcb81acc59f3b34ba3efd5f42) · [IndicTrans2 model](https://huggingface.co/ai4bharat/indictrans2-indic-en-dist-200M)

## Official archive and retained data

Two page-1 passages were transcribed from checksum-verified retained AICTE scans covering the 2011–12 extension and revised 2007–08 order. The excerpts establish historical authority and applicability. Personal details, original signatures and intake figures were excluded. The replay added zero rows. Of 683 reconciled archive versions, 485 are searchable, 89 remain excluded by archive policy, 56 need extraction review, 31 have extraction without searchable passages, 16 are structured-only, four have unresolved provenance and two have a missing original file with retained derivatives. Two additional HTML article bodies examined contained individual internship information and were withheld. Ten other image-only documents from the targeted sample need further review.

All 246 facts and every opening chunk and vector matched their original row hashes. The archive now contains 19,355 chunks and 19,355 vectors, including two additive historical rows. The five source families, 47 categories, 15 domains, model identifier, dimensions and database revision were preserved. PostgreSQL is 17.12 with pgvector 0.8.7 and migration `0004_chat_requests`. The coverage inventory counts eligible tagged chunks, versions, families and years in all 47 categories. It identifies 45 categories with at least one eligible tagged passage. Answerability still requires authority, applicability and substantive passage or structured-record support. Working-professional fees, historical route-specific records and final 2027–28 CAP and fee publications retain their prior limitations. The historical DSE `%` versus stored percentile-unit discrepancy retains its explicit qualification.

## Controlled comparison

The same versioned sample comprised 469 eligible archive versions, 615 parent chunks and 42 queries. Twenty-one were previously exposed grounding probes with usable strict labels. The other 21 were three known document intents expressed in all seven forms. This diagnostic is smaller and more targeted than production validation.

| Fused configuration | Document Hit@5 | Document Recall@50 | Literal passage Recall@50 on eligible labels |
| --- | ---: | ---: | ---: |
| Original E5 | 21/42 | 34/42 | 7/21 |
| Section-aware E5 | 23/42 | 33/42 | 9/21 |
| E5 child passages | 23/42 | 27/42 | 4/21 |
| Metadata-enriched E5 children | 33/42 | 37/42 | 10/21 |
| Original MiniLM | 24/42 | 36/42 | 11/21 |
| Metadata-enriched MiniLM children | 35/42 | 39/42 | 11/21 |

The original-language and canonical dense lanes alone had different misses. The best fusion recovered the source on 39/42, below the 95% candidate gate, and the literal support on 11/21. E5 enrichment located all 21 eligible exposed documents at top five while locating 12/21 matched-form sources. These results show a concrete benefit from carrying source and section labels into the search representation and a separate bottleneck in recovering the supporting passage.

The archive audit preserves all 31 original strict grounding labels. Fifteen locator labels expected a specific fragment beyond what the question requested, five require adjudication of the label or the matching passage, seven expected restricted personal records, three expected material outside the approved programme scope, and one had directly usable baseline literal support. Under the gold controls, seven already matched baseline literal support, seven matched in the tested parent or section controls, and 21 had a safe exact child span in the approved scope. Same-parent expansion preserved all 21 spans. These controls establish exact-text availability and attribution. Independent review still has to establish that a span entails the actual claim, with its subject, year, authority, scope and qualifications intact.

The pinned MiniLM INT8 cross-encoder was also tested with 128 tokens and three inference threads. Three of seven diagnostic forms supplied candidates. For those three, median cumulative latency was 1.27, 2.52, 5.02 and 7.69 seconds at pools of 5, 10, 20 and 30. Cold load was 2.31 seconds. Across all seven probes the 5-candidate path left Hit@5 at 2/7. Larger pools dropped to 1/7 and no selected excerpt satisfied the downstream requested claim in this diagnostic. Empty pools were counted as misses and excluded from the latency median. MiniLM reranking remains outside production. [Cross-encoder checkpoint](https://huggingface.co/cross-encoder/mmarco-mMiniLMv2-L12-H384-v1/tree/1427fd652930e4ba29e8149678df786c240d8825)

The resumed passage experiment matched the original index fingerprint and reused the saved enriched MiniLM index. It retrieved all safe parents within each of the five shortlisted versions and ranked children using actual passage words and original or canonical E5 parent similarity. The right document entered the shortlist on 20/21 labels. An eight-span budget per document recovered 11/21, with or without same-parent context. Increasing the budget to 16 and 32 yielded 12/21 in each case. Supplying the correct document still recovered only 11/21 at eight spans. Searching all safe children inside the correct version located all 21 literal labels. These results show one source miss and nine additional shortlist cases where the expected span fails to make the eight-span cut. The strict label audit and absence of defined substantive predicates in this subset prevent treating a literal recovery as verified grounding.

## Frozen evaluation scorecard

| Metric | Phase 7H | Phase 7I |
| --- | ---: | ---: |
| Focused benchmark, baseline route | 135/136 | 135/136 after the C085 service-error recheck |
| Focused corrected C092 label diagnostic | 136/136 | 136/136, independent adjudication pending |
| Previously exposed 70, baseline route | 64/70 | 64/70 |
| Exposed components, parallel route | 193/350 | 192/350 |
| Exposed development partition | 120/209 | 118/209 |
| Exposed former validation partition | 73/141 | 74/141 |
| Production-path documentary Hit@5, former validation | 38/54 | 29/54 |
| Wide top-30 diagnostic, former validation | 48/54 | 35/54 |
| Complete document scenarios, former validation | 4/23 | 5/23 |
| Literal support, former validation | 7/31 | 4/31 |
| Complete grounding scenarios, former validation | 2/31 | 2/31 |
| Substantive grounding | Review pending | Review pending |
| Exact numerical former validation | 44/44 | 44/44 |
| Required parameter checks, former validation | 43/44 | 43/44 |
| Native Hindi, former validation | 3/21 | 3/21 |
| Native Marathi, former validation | 6/26 | 6/26 |
| Locked fresh 70, historical 1,050, fresh final 350 | Gated | Gated |
| Original acceptance | 29/48 | 29/48 passed, 17 failed, 2 blocked |

Other former validation forms scored English 16/21, Roman Hindi 15/17, Roman Marathi 10/18, mixed Hindi 14/19 and mixed Marathi 10/19. Document response median was 3.41 seconds and grounding response median was 5.94 seconds on the original parallel run. The full 350-case median across timed paths was 128 ms, which includes faster structured and behaviour cases. The overall score therefore masks both documentary tail latency and misses in native Hindi and Marathi. The separate archive disclosure check flagged 281 personal internship chunks and observed zero restricted hits on six live keyword/hybrid probes. The unit suite passed 227 with 29 environment-dependent skips, 10/10 frontend unit tests passed, and Chromium reached the live backend. The database-ready endpoint and 384-dimensional encoder were verified. The Docker named pipe remained inaccessible from this session while localhost API and direct PostgreSQL access worked.

## Genuine local generation

| Model | Complete gold synthesis | Factual markers | Citation markers | Entailment | Median across 22 probes |
| --- | ---: | ---: | ---: | ---: | ---: |
| Qwen2.5-1.5B Instruct Q4_K_M | 0/14 | 8/14 | 0/14 | 3/8 | 11.38 s |
| Qwen3-4B Instruct 2507 Q3_K_M | 1/14 | 2/14 | 2/14 | 4/8 | 43.50 s |

Both models ran on CPU through the existing llama.cpp server, one at a time, with one inference slot, a 1,024-token context and three threads. Prompts covered two authoritative evidence families in all seven forms plus eight entailment probes. The 4B run produced 11 empty synthesis responses at the 45-second request budget. Its minimum sampled free RAM was about 0.64 GiB. The host has 15.24 GiB of RAM and the verified GGUF uses about 1.93 GiB on disk. A 7B–8B trial was deferred given available RAM and the measured latency. The older 2/5 Phase 7H generation diagnostic used different prompts and remains separate. The default answer path continues deterministic evidence rendering. [4B model card](https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507)

## Service errors and recovered regression performance

The opening Phase 2 retrieval run scored 25/30. With the model server stopped, a same-code recheck recovered four cases and returned 29/30. F02 still triggered PostgreSQL `QueryCanceled` at the existing two-second statement limit. The concurrent C085 failure also recovered, bringing focused baseline to 135/136. The original runs remain available. The remaining C092 strict failure concerns the expected source version and still requires an independent decision.

The final code computes the same conjunction and disjunction once in a materialized PostgreSQL CTE for regulated-fee retrieval. Source scope, the two-second budget, lexical weights, candidate limit and ordering are held constant. An F02 plan comparison measured 1.17 seconds versus 0.66 seconds. An alternated 30-query comparison preserved every ordered candidate list. Global use increased the measured 95th percentile from 1.14 to 1.27 seconds, so the new plan is scoped to the affected fee topic. In the same paired run, F02 improved from 1.14 to 0.94 seconds and the second fee probe rose from 0.36 to 0.39 seconds. The broad optimisation trial recovered answers for six of eight original parallel service errors. Two remained unavailable, and all eight still failed their original checks. This is a separate experiment and contributes no passes to the frozen 350. The original Phase 3 checks scored 154/154 and canonical intent 47/47. Phase 4 scored 140/140, with 70/70 held out, 35/35 numerical and 220/220 citation checks.

Implementation checkpoint `e7d76a8` passed Ingestion, Backend, Frontend and Compose. The final checkpoint includes the query-performance correction and this report. [Implementation GitHub Actions run](https://github.com/Atharva2007create/MMCOE-Vector/actions/runs/49137617358)

The final scoped replay passed **30/30 Phase 2 retrieval queries** and **13/13 exact queries**, with 28 original keyword plans, two materialized fee plans and zero SQL errors. Targeted documentary and retained-archive tests passed **41/41**. A fresh read-only integrity check after the interruption matched the recorded final database byte for byte at the row-fingerprint level.

## Focused passage-recovery follow-up

The parallel route now searches the original passage text within up to three already applicable document versions when the first candidate list lacks evidence for a defined institutional predicate. Passage text drives ranking before the 64-passage cap per version. This recovered later sections of the International Relations Cell archive that fell outside a page-order scan. The verifier can join adjacent lines of one original chunk to recover a split predicate, preserves adjacent qualifications and requires an applicable active source. Official-source locator responses in the parallel route cite the document title directly, with Hindi and Marathi labels and the official title preserved. The baseline remains the default.

Six targeted live archive probes covered hostel fire protection, MMCOE's founding year, three International Relations Cell activities and support for student and faculty entrepreneurs. With the correct document shortlisted and the first-stage answer span deliberately unavailable, the control recovered **0/6** and the ranked second pass recovered **6/6**, with a supplemental-path range of approximately **31–101 ms**. With normal retrieval, both current routes answered **6/6** with the expected official citation. The prior page-order version of the parallel route answered **3/6** on these probes. These are focused public-evidence regressions. They provide no independent credit against the frozen 350, and the original acceptance score remains **29/48**.

## Reproduction and review

The [machine-readable results](../../benchmarks/phase7i/results.json) include the frozen component dataset hash, form and component scores, candidate lane comparisons, safe evidence IDs, archive coverage, protected check groups and integrity. The [acceptance matrix](../../benchmarks/phase7i/acceptance.json) retains every original criterion. The environment and input files for the two model experiments are documented [with their runners](../../benchmarks/phase7i/README.md). Independent review is still required for P7-14, P7-20 and the C092 source-version adjudication. The frozen C092 label and proposed metadata interpretation are recorded separately. No approval is inferred from mechanically matching evidence. Fresh 70, 1,050 and 350 scenario runs remain gated. No Phase 8 or public deployment was started.

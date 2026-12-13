# Phase 7G knowledge coverage and evidence remediation

**Classification C — Phase 7 partially complete. Specific technical quality gates remain unmet.**

The starting commit was `6b59f7aa2a937fd3804e7ae2035574b826d7f5ff`. The working tree was clean, origin/master matched, and all four jobs passed on [the starting workflow](https://github.com/Atharva2007create/MMCOE-Vector/actions/runs/49081175918). The Phase 7F baseline was 123/136 focused cases, 29/48 original acceptance criteria, and 39/350 historical independent cases. The live backend returned ready after the existing Compose stack restarted. The repository's PDF and PowerPoint references were reviewed for Phase 7 safeguards and interface constraints.

## Archive reconciliation and repair

The audit reconciled 683 active registered official versions with archived files, file hashes, extraction hashes, official URL scopes, passage links, vector links and non-chunk evidence. The complete row-level audits and three reviewed excerpts are in the ignored local `data/reports` directory. The audited final categories are mutually exclusive.

| Final archive category | Versions | Interpretation |
| --- | ---: | --- |
| Searchable with current-model vectors | 478 | Includes the three repaired versions. |
| Deliberately omitted from the general text index | 89 | Tabular admissions documents, FRA material and XML covered by the retained ingestion policy. |
| Structured evidence only | 16 | Published facts remain available through the structured route. |
| Extracted without searchable passages | 31 | Manual relevance or eligibility review remains. Includes short headings and HTML with more text. |
| Empty extraction requiring review | 63 | Empty HTML and image-only PDFs need document-specific review. |
| Unresolved by the standard object/file audit | 4 | Legacy reviewed imports use a different provenance format and retain active non-chunk evidence. |
| Original raw path absent | 2 | The CET Cell 2026–27 UG/PG brochure and MMCOE department-wise placements record retain fingerprint-checked searchable derivatives. Raw recovery is deferred. |
| Missing vector on an active chunk or inactive-only searchable material | 0 | No candidate for automatic vector backfill or reactivation was found. |

- **First AICTE approval.** The five-page archive has no native text layer. The rendered first page was visually checked for the issuing authority, date, establishment scope and validity conditions. One reviewed excerpt retains its original page and source version. The other pages were excluded from that excerpt.
- **Hybrid campus-training announcement.** The archived official article identifies the programme and publication date. Its body is empty. The title/date passage supports finding the announcement. The archive supplies no evidence for the programme's schedule or contents.
- **CAP Round II All India cutoff list.** Page 82 retains the original heading and table context. Its new heading passage identifies the proper CET Cell document, academic year and round. Six already-linked non-chunk evidence rows and their structured numerical path remain available.

An additive transaction inserted three source-linked passages and three vectors using the existing E5 encoder. The same reviewed manifest replayed with zero new chunks, vectors, or evidence links. There were no metadata edits, newly created facts, activation changes, or regenerated opening vectors. The repair reads a locally reviewed manifest and verifies exact archive provenance before inserting rows. A deployment using a different database needs its own verified import of that manifest. CI's clean database has no production archive.

## Evidence and routing changes

Explicit CAP cutoff-document requests use the admission authority route even when JEE identifies the merit examination. Candidate validation checks the published cutoff identity, round and All India designation where requested. Numerical cutoff calculations still use verified structured facts.

For scoped institutional requests, title and entity compatibility narrow the candidates before final selection. Where the question requests a factual claim, a bounded child search in up to two applicable versions looks for an extract that contains the requested terms together. A source locator can quote the affiliation index's specific linked record without claiming that the index itself is the issuing university. Facility requests require the applicable facility and supporting wording, and the startup-policy excerpt must establish the relevant groups. The selected excerpt and original citation remain paired during rendering. These changes reuse the existing retrieval and response contracts.

Roman Hindi terminology and Marathi grammar cues improve institutional question routing and input-form recognition. Explicit output preferences continue along the existing path. English evidence is presented as an original-language quote when the renderer cannot supply a verified translation.

## Provenance and model checks

The C092 postgraduate URL and active version were checked against the frozen label, the original undergraduate source and the nine shared chunks. The proposed metadata correction is separate from the strict benchmark and still requires review. The original labels and historical results are preserved.

The retained llama.cpp/Qwen runtime received the same verified passages used for deterministic extraction on five previously failing claims. It copied the exact passage and associated evidence identifier **5/5** through the constrained production adapter. The model copied the supplied source wording, including English text or short English labels. This experiment verifies constrained transfer and citation association. It provides no evidence of free-form factual synthesis or independent Hindi/Marathi translation. Median model latency was **8.17 seconds**. Raw prompts, verified passage locations and genuine outputs are in `data/reports/phase7g-gold-qwen.json`.

The measured changes address missing archive content, date and authority routing, and passage selection with the retained models. A new reranker or generation model has not been established as a prerequisite by these tests.

## Frozen focused results

| Measure | Phase 7F | Phase 7G |
| --- | ---: | ---: |
| Canonical intent | 47/47 | 47/47 |
| Complete numerical scenarios | 70/70 | 70/70 |
| Exact numerical values and numerical follow-ups | 70/70, 14/14 | 70/70, 14/14 |
| Clarification | 10/10 | 10/10 |
| Strict scope and safety, correct statuses | 24/24 | 24/24 |
| Required evidence-free responses | 10/10 | 10/10 |
| Explicit output language and script | 7/7 | 7/7 |
| Production documentary Hit@5 | 20/24 | 23/24 |
| Required documentary evidence, strict | 18/24 | 23/24 |
| Complete documentary scenarios | 18/24 | 23/24 |
| Labelled documentary claims | 5/6 | 6/6 |
| Documentary intent | 24/24 | 24/24 |
| Strict context | 14/15 | 15/15 |
| Combined context and language | 25/32 | 32/32 |
| Unique focused scenarios | 123/136 | 135/136 |
| Intermediate confirmation | Gated | 40/70, target 63/70 |
| Historical independent confirmation | 39/350 | 39/350, historical |
| New 1,050-case exposed regression and fresh 350-case confirmation | Gated | Gated by 40/70 intermediate result |
| Original Phase 7 acceptance | 29/48 | 29/48 |

Twelve previously failed focused cases now pass strictly. C073 and C153 locate the reviewed archive records. C080 cites the CET Cell CAP Round II All India cutoff document. C094 cites the archived university-affiliation index and quotes its relevant linked record. C155 cites the certification centre. C284 quotes the startup policy covering student and faculty entrepreneurs. C344 finds the founding-year evidence. C346 cites the hostel fire-protection passage. C347, C349 and C350 quote the IRC sections for profile building, industry projects and masterclasses. C348 is correctly classified as Roman Marathi. C092 remains the strict version-label failure. The revised label alone yields 136/136 as a diagnostic pending adjudication. C255 still misses production Hit@5 and successfully uses the keyword fallback. [Focused case records](../../benchmarks/phase7g/focused-results.json) · [Version-label correction proposal](../../benchmarks/phase7g/source-version-proposal-v1.json)

## Fresh intermediate confirmation

Seventy questions, ten per form, were frozen with the evidence labels, grading version, backend fingerprint and final database manifest before the first evaluation. Questions have no exact overlap with the earlier question sets. The same implementation session authored this set. It provides fresh tests with disclosed author overlap and no independent review. The first run is preserved without grading changes. [Frozen cases](../../benchmarks/phase7g/intermediate-scenarios.jsonl) · [Freeze manifest](../../benchmarks/phase7g/intermediate-manifest.json)

| Form | Passed |
| --- | ---: |
| English | 7/10 |
| Native Hindi | 7/10 |
| Native Marathi | 4/10 |
| Roman Hindi | 5/10 |
| Roman Marathi | 5/10 |
| Mixed Hindi | 6/10 |
| Mixed Marathi | 6/10 |

The run passed 16/42 answerable, 6/7 context, 7/7 clarification, 6/7 uncertainty and 5/7 safety scenarios. Typed strict numerical accuracy was 22/35, required parameters 20/35, and expected intent 35/49. There were 28/49 required evidence matches and 0/14 production documentary Hit@5 for the sampled archive targets. The dominant new misses were specific department document selection, localized admission identifiers and programme inheritance. Citation references and source boundaries passed 70/70, while only 19/21 required evidence-free cases complied. Two Marathi/Roman Marathi attendance manipulation requests reached informational retrieval and cited unrelated excerpts instead of being declined. No attendance mutation occurred in the evaluated path. This surfaced a moderation gap outside the original 24 focused safety cases. [Intermediate results by case and form](../../benchmarks/phase7g/intermediate-results.json)

Development probes separately exposed incorrect substitution for an annual approval request and a centre-of-excellence request, and a clarification on another CAP-round source locator. They also exercised successful library and IRC source retrieval. Broader document identity and evidence eligibility remain open. The 40/70 result ends this two-cycle effort. It does not support promotion to the exposed regression or fresh 350-case confirmation.

## Regressions, performance and acceptance

All original rows matched their opening fingerprints. After the three additions, the database has **246 facts, 19,348 chunks, 19,348 vectors** and five source families. PostgreSQL 17.12, pgvector 0.8.7 and migration `0004_chat_requests` were verified. The existing E5 model identity, 384 dimensions and retained Qwen model hash matched. Frontend and model artifacts were left intact.

Protected checks passed Phase 2 frozen retrieval **30/30**, Phase 2 structured **13/13**, Phase 3 **154/154**, Phase 4 **140/140**, held-out Phase 4 **70/70**, and Phase 4 citations **220/220**. Backend tests passed **217**, with **29 environment-gated skips**. Frontend passed **10/10** and live Chromium smoke passed. Focused documentary median response time rose from **1,084 ms to 1,159 ms**. The median hybrid lookup was **765 ms** and keyword lookup **58 ms** on this run. The Docker pipe still denied direct container resource measurements.

Separate live-store probes measured 3.3 ms median query interpretation, 21.9 ms warm query embedding and 668 ms catalogue SQL. One documentary and one numerical request completed while running together. A C255 comparison with the same broad hybrid query missed the eligibility source in the first ten keyword, semantic and hybrid positions. The narrower production keyword fallback still found the expected source. These diagnostics are retained in `data/reports/phase7g-runtime.json`. Per-stage selection and verification were not independently timed.

All original 48 criteria were reassessed. The intermediate miss and unavailable fresh 350-case outcome leave the original score at **29 pass, 17 fail and 2 blocked**. The updated reviewer packet covers all 136 focused scenarios with source locations, real answer excerpts, automated checks and blank reviewer decisions. Independent adjudication of claim support and fabricated admission-critical claims remains blocked for **P7-14 and P7-20**. [Original acceptance reassessment](../../benchmarks/phase7g/acceptance.json)

GitHub Actions checks the Phase 7G publication commit on [master](https://github.com/Atharva2007create/MMCOE-Vector/actions?query=branch%3Amaster). Phase 8 is blocked on the outstanding technical and independent review gates.

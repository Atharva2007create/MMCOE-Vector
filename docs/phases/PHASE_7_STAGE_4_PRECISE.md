# Phase 7 Stage 4 verified publication and clause checks

**Decision — open, private only.** Started at d3ab5ca on master, also the remote tip at the opening check. Its four CI jobs passed in [run 52692101145](https://github.com/Atharva2007create/MMCOE-Vector/actions/runs/52692101145). No changes to production, frozen labels, privacy, inference provider, archive or scoring. No paid calls. No Stage 5 work.

## What changed

1. The private publication selector recognises a locator request for one named PDF. It queries a bounded set of active verified fact and version pairs, checks official authority, stable URL, institute, year, programme, branch, route and round, then cites the file and its year. It refuses to guess between editions. Questions requesting amounts, seat data or other facts do not use that shortcut. It does not turn a title into evidence for an admission condition.
2. The precise selector adds an explicit quoted field or phrase constraint inside one already bound archive section. A unique complete prose unit or labelled row must satisfy every requested term. The full condition stays with the row. Duplicate or missing labels, competing rows, unsafe content and unsupported spans cannot provide a selected row. The existing edition and feedback guards take precedence. A changed row locator invalidates the citation. Archive excerpts remain descriptive only.

The selection code receives no answer keys. The two additions target explicit user requests. Neither was triggered by the 70 exposed grounding prompts. The 17 source-correct misses ask for page locations without specifying the particular body clause being scored. Returning arbitrary rows to match hidden fragments would give unsupported relevance to those rows.

## Original strict results

Each replay used the unchanged 280 IDs, questions, expected versions and literal evaluator. The table gives the original evidence candidate, the publication step and final precise step in order.

| Check | Opening | Publication | Precise |
|---|---:|---:|---:|
| Grounding | 36/70 | 36/70 | 36/70 |
| Literal claim | 36/70 | 36/70 | 36/70 |
| Expected source | 53/70 | 53/70 | 53/70 |
| Expected status | 57/70 | 57/70 | 57/70 |
| Parameter scenarios | 65/70 | 65/70 | 65/70 |
| Intent | 70/70 | 70/70 | 70/70 |
| Conversation | 70/70 | 70/70 | 70/70 |
| Four distinct panels | 241/280 | 241/280 | 241/280 |

Zero case gains or losses at each step. No changes to pools, claim hashes, citations, response statuses or individual checks. Neither increased refusal nor extra text accounts for a gain. Grounding reference format, source boundary, language and form were each 70/70.

## Separate task checks

- Named-file controls over all four existing active verified publications improved from 3/12 to 12/12. English, Hindi and Marathi each went from 1/4 to 4/4. The criterion was an actual citation to the requested version, URL and title. These are three phrasings of four documents already present in development. This does not measure current-admissions factual accuracy or independent generalisation.
- Direct current-turn parsing stayed at 70/70 and 260/260 fields. Parameter cases 21, 28, 35, 42 and 49 correctly parsed the requested seat, passed numeric and source checks and suppressed retention. Changing retained context to satisfy these five would violate privacy. No stored seat values were added.
- All 57 cited answers passed the original-span check, including 53 exact expected versions. Thirteen uncited responses remain strict status failures. No automatic equivalence credit for redirects, safe abstentions, paraphrases or a link to the right document.
- No independent semantic ballots were available. Independent review remains pending for 70/70, with 68 distinct prompt/response packets. No genuinely unseen verified panel was available. No independent semantic passes are claimed.

## First observed obstacle per grounding miss

The version and case registry is in [precise-registry.json](../../benchmarks/phase7-stage4/precise-registry.json). [precise-paths.json](../../benchmarks/phase7-stage4/precise-paths.json) gives every case's expected version digest, evidence location, review state, first obstacle, pool and citation positions before and after, status and failed checks. Positions are first-seen unique versions and citation order, not model relevance scores. The ordinal is archive order within an edition. First-obstacle categories below separate the earliest applicable constraint from downstream symptoms. A frozen strict pass is not a certificate of current applicability.

| Cases | First obstacle and disposition |
|---|---|
| 33, 38, 59 | Conflicting expected versions. Identical questions 33/47 and 38/59 have different labels. 47 passes. 33 resolves to the destination only. 38 and 59 also lack a disclosable body. Independent label review needed. |
| 20 | The question specifies 2024–25 DSE, the expected edition is 2025–26. The requested edition stays selected. |
| 21 | The 2022 title and 2025 content conflict. Clarify rather than cite the wrong year. |
| 36, 43 | Different course detected. Both request clarification. |
| 37, 68 | Course excluded in 37. Generic navigation text in 68 went out of scope and has no eligible literal. |
| 28, 34 | Ambiguous locator. Neither expected literal has an eligible body match. |
| 44, 49, 52, 58 | No body passed disclosure checks. Unavailable pending safe official evidence. |
| 48, 54 | Same final destination without established edition equivalence. The misleading MBA alias in 48 cannot certify Computer Engineering material. |
| 03, 12, 65 | Correct version, missing clause in the bounded pool. Screened matches at page 12 (48/119), page 97 table 1 row 2 (215/300) and page 10 (31/33), respectively. A page locator alone does not identify those rows. |
| 01, 22, 23, 27, 31, 35, 41, 50, 55 | Expected version among department options and literal somewhere in captured evidence, omitted from the released answer. Department or entry needs disambiguation before asserting a particular fact. |
| 07, 42, 56, 60, 67 | Single destination with an unrequested body fragment absent from the reply. In 60 the earlier OCR artefact stays excluded. |

The 17 exact-source misses are possible targets for clause-level review. Three are pool misses and fourteen are output omissions. Their requests do not uniquely specify the hidden text. None has a fully verified expected version for a current admissions assertion. The other 17 lack the required exact source, including the thirteen status failures 21, 28, 34, 36, 37, 38, 43, 44, 49, 52, 58, 59 and 68. Resolving these requires appropriate scope, authoritative versions, safe public evidence or benchmark adjudication. It is not established that all are chatbot defects or that all are benchmark errors.

## Source and disclosure audit

121 versions in the expected/cited union. All 70 expected records passed official-domain and extraction digest checks. Raw archive checks succeeded for 68. Cases 06 and 12 lack confirmed raw matches and are PARTIALLY_VERIFIED. Every other case (01–05, 07–11, 13–70) is UNVERIFIED. These are case counts, not a claim of 68 unique versions. No fully verified target exists in the 70. The four fully verified active structured publications are outside this panel.

All 70 expected fragments occurred in archived text. Only 59 were present in an eligible full body. The 11 excluded cases are 09, 28, 34, 38, 44, 49, 52, 58, 59, 63 and 68. Compared the released clause hashes for 09 and 63 against their active section heading hashes. Both passing answers released headings only. Nine others failed strictly. No privacy or injection rule was relaxed.

## Protected checks and latency

Phase 2 retrieval 30/30, exact 13/13. Phase 3 154/154. Multilingual 140/140, held-out 70/70, years 77/77, numbers 35/35, citations 220/220, consistency 20/20, safety 21/21, taxonomy 47/47 and focused 18/18. No individual protected mismatches. All recorded database table fingerprints matched, including 246 facts, 19,355 chunks and 19,355 E5-small vectors. Six documentary facts present. Statement timeout remained 2 seconds.

Local P95 in milliseconds, retrieval / full service. Measured with the existing harness including active per-request selection. Model initialisation is separate. These are private application calls, not browser timings.

| Workload | Evidence | Precise |
|---|---:|---:|
| Single, all answers | 318.02 / 333.43 | 378.30 / 394.26 |
| Single, grounding | 590.52 / 597.08 | 599.33 / 607.21 |
| Five users 1, all answers | 755.02 / 763.07 | 861.18 / 870.92 |
| Five users 1, grounding | 1007.65 / 1016.07 | 1265.10 / 1272.64 |
| Five users 2, all answers | 609.44 / 620.36 | 792.16 / 800.00 |
| Five users 2, grounding | 1040.50 / 1047.09 | 1151.35 / 1159.92 |

Publication-step single P95 was 388.09 / 396.13 overall and 699.49 / 707.49 for grounding. Both final five-user runs had zero errors, failed operations, drift or outstanding connections. P95 rose versus saved baseline but stayed under 2 seconds when warm. First model preparation took 2962.92 ms versus 2434.07 previously. The frozen timings do not exercise new file or explicit field lookups.

Ruff passed. Selected non-integration pytest run passed 212 tests with 30 deselected and one Starlette deprecation warning. A final additional citation mutation check passed in an 18/18 focused rerun, overlapping the first suite. Live database tests were performed through the replay and protected harness. No public code changed.

## Reproduction and decision

Run replay.py with publication and precise separately against the pinned local checkout and database, then clause_audit.main with evidence and each label. Use archive_registry.py precise, selection_paths.py, publication_check.py, concurrency.py precise and guard.py precise with new output paths. Use directory_check.run with ClauseNavigator and refined_form for original-span and parameter checks. Writers protect existing runs. The ledgers contain hashes and outcome metadata only.

Stage 4 remains open. The selector is private. Stage 3 remains separately open for engineering document recall 66/70, original and older Hindi 8/10 each, exposed P95 2.401 s, concurrent P95 2.460 and 2.408 s, C092 source validation 135/136 and independent source qualification. The newer-source 12/14 results are development diagnostics only. Promotion requires the outstanding source, quality, privacy and performance gates and independent review.

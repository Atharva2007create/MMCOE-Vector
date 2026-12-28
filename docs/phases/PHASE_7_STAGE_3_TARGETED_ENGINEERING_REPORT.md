# Phase 7 Stage 3 — Engineering retrieval

**All three targeted engineering gates passed. Stage 3 remains open.** Document Recall@30 is 66/70. The two mission and two trust-history questions lack a top-30 document. Both source diagnostics lost one passage hit. No promotion. The recovery workload and final data checks are recorded below. GitHub Actions verifies the software separately.

**Scope.** Continue from `aa122100c65a0d0561426331a632d71d2c962c3f`. Only the private evaluation selector and tests changed. The existing application, UI, database schema, corpus, inference configuration, weights and query limits stayed in place. There were no paid requests, no hosted inference, no deployment and no work on subsequent stages.

### Engineering scorecard

The same 70 questions, reference versions and supporting clauses were used at every step. Rank zero denotes absence. Counts below refer to the frozen labels. Native Hindi and native Marathi each have a separate threshold. The gated language metric also requires the five other forms to reach 9/10.

| Target | Opening | First live | Frozen live | Minimum | Gains | Losses | Decision |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Evidence package /70 | 53 | 68 | 68 | 67 | 15 | 0 | Pass |
| Passage Hit@5 /70 | 42 | 68 | 68 | 63 | 26 | 0 | Pass |
| Native Hindi document Hit@5 /10 | 6 | 8 | 9 | 9 | 3 | 0 | Pass |
| Native Marathi document Hit@5 /10 | 6 | 10 | 10 | 9 | 4 | 0 | Pass |

### What changed

**Packaging.** Of the original 28 passage misses, seven had no candidate, ten crossed the 24-window boundary and eleven remained at ranks 6–24. The ten admitted omissions were all still present after deduplication at positions 37–359. In one case deduplication moved 140 to 139. No per-source quota or privacy rejection explained those ten losses. Earlier scoring gave repeated generic words more weight than a particular eligibility, amount, date, programme or other requested field. Those observations come from the opening ledger. The causal interpretation comes from the paired changes below.

The private selector applies the existing screening before indexing. It links a scheme’s official section heading to the benefit, eligibility and other sections within the same version. It uses institution and department context for MMCOE. Explicit source, topic, version, programme, year and privacy constraints remain in force. At most four matching versions are inspected for additions, with 64 entries per version and 48 proposals in total. At most ten field-based windows compete for places inside the same 24-window package. The first diversity pass admits one per parent. Other distinct clauses from that parent remain eligible. A containing window may consolidate a smaller window only within its original parent and provenance. Overlap alone cannot erase a distinct clause.

**Ordering.** A bounded local score combines heading and clause agreement, information type, local vocabulary, concentration and prior rank. The first two direct anchors are prioritised. At most three competing clauses can enter the front. Definitions must relate to the requested term to earn the extra boost. Existing recurring-payment evidence and exact dates get additional protection. The engineering membership digest agrees on every question between the second packaging step and every cached ordering and document step. Article bodies and expected IDs are never search features. Only the evaluator reads expected evidence.

**Document selection.** Existing E5-small and local IndicTrans2 remain in place. The native view retains four original documents and can add one corroborated version from the first five passages using a bounded title, section and archive-path match. Scheme headings may supply subject context for a separate answer section. No new programme or year filter is inferred from translation. An approved top-five alternate hit can corroborate a version even when it already leads the fused passages. The additional work is in memory. The SQL statement limit stays at two seconds.

### Paired development record

The next table records every substantive engineering run. The package and rank steps use the saved positions and translations and exclude latency. Counts start at 53 packages, 42 passage hits, Hindi 6 and Marathi 6. The four final columns list **gained / lost** one-based case numbers relative to the preceding row. Case IDs, exact support hashes and full ranks are in the paired ledger. Interim controls that informed selection are exposed development data.

| Step | Change | SHA prefix | Pkg / P5 / HI / MR | Pkg ± | P5 ± | HI ± | MR ± |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Field slots and section links | 42a91856a3 | 66 / 42 / 6 / 6 | 5, 14, 26, 28, 31, 34, 35, 36, 45, 47, 54, 55, 63 / – | – / – | – / – | – / – |
| 2 | Institution-level section preference | 95c190d87f | 68 / 42 / 6 / 6 | 1, 2 / – | – / – | – / – | – / – |
| 3 | Local clause ordering | bc99a895d0 | 68 / 63 / 6 / 6 | – / – | 1, 2, 5, 9, 13, 14, 25, 26, 28, 31, 33, 34, 35, 36, 40, 45, 47, 51, 55, 56, 57, 58, 63, 65 / 43, 44, 49 | – / – | – / – |
| 4 | Condition and periodicity matching | 85758e7ac2 | 68 / 65 / 6 / 6 | – / – | 46, 54 / – | – / – | – / – |
| 5 | Keep anchors for weak cues and supported periods | fe53547e16 | 68 / 68 / 6 / 6 | – / – | 43, 44, 49 / – | – / – | – / – |
| 6 | Native document corroboration | fe53547e16 | 68 / 68 / 9 / 10 | – / – | – / – | 26, 45, 54 / – | 5, 14, 28, 47 / – |
| 7 | Protect dated references and first five windows | 6ca8299bd1 | 68 / 68 / 9 / 10 | – / – | – / – | – / – | – / – |
| 8 | Require body and title signals, fix token boundary | 5c50750057 | 68 / 68 / 9 / 10 | – / – | – / – | – / – | – / – |
| 9 | Require shared title and clause terms or scheme context | 904275df44 | 68 / 68 / 9 / 10 | – / – | – / – | – / – | – / – |
| 10 | First live translation | 904275df44 | 68 / 68 / 8 / 10 | – / – | – / – | – / 26 | – / – |
| 11 | Admit translated leaders | 5739d5979c | 68 / 68 / 8 / 10 | – / – | – / – | – / – | – / – |
| 12 | Final live order | fdb397f69d | 68 / 68 / 9 / 10 | – / – | – / – | 26 / – | – / – |

The first ranking step gained 24 top-five hits and lost three recurring payments. The next step recovered two more conditions but retained those losses. On the exposed original 70 it reduced passage hits to 57. The more conservative order recovered the three payments. A dated regulation and a generic training match led to further safeguards. The last cached run restored all five original-panel totals. No diagnostic question informed any change.

The first live attempt on selector `904275df44` exposed one cached translation difference. The saved translation of case 26 was flagged invalid by the earlier validator. Current canonicalisation retains the section number after removing spaces around punctuation and accepts the English view. The matching passage arrived third in that lane but its document was sixth. Allowing a leading translation hit to compete for a document slot alone left the same document sixth. A direct trace then showed that the right version was already fifth in the intermediate document ranking. It was skipped because it was present. A competing version with a 49.85 field score displaced the existing version supported by a stronger window at 51.75. The final comparison protects an incumbent with equal or better support. The targeted replay restored document position five, retaining passage position three and the same candidate membership. Both full engineering results are preserved. Verification stopped after 53 and 30 original control rows respectively, before any source diagnostic or reliability run. These partial control attempts stay local and contribute no scores. The replacement candidate `fdb397f69da30c440132bf5a4017f403b47f8bf4586f844f20c91cfaba7fa205` was then frozen. Only that candidate saw the two source diagnostics. Live comparisons on the same questions take precedence over cached traces.

### Engineering case audit

Each reference below refers to the original official evidence label. The short version and clause fingerprints resolve to the unchanged engineering fixture through the paired JSON. Rank triples are document / supporting candidate / package position. The opening reason is the observed last step. The notes describe the relevant field or competing context. The report contains no private passage text.

| # | Question | Version/anchor | Opening | Step | Final | Diagnosis |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | institution-mission-english | 620e61f8a/deafbc625 | –/319/– | budget | –/4/4 | Campus mission heading competed with department mission headings. |
| 2 | institution-mission-roman-hi | 620e61f8a/deafbc625 | –/–/– | candidate absent | –/3/3 | Roman Hindi missed the institute-level section in the source window pool. |
| 3 | parent-trust-native-hi | 95bb82261/fcaa09e5a | –/–/– | no eligible window | –/–/– | No eligible window. A combined heading and parent triggered the personal listing guard. |
| 4 | parent-trust-roman-mr | 95bb82261/fcaa09e5a | –/–/– | no eligible window | –/–/– | No eligible window. The same parent is excluded for Roman Marathi. |
| 5 | naac-review-native-mr | 7527f435f/15903e775 | –/–/– | candidate absent | 5/3/3 | Native acronym and verification wording failed to surface the official accreditation heading. |
| 9 | aircraft-design-roman-mr | 7dac0a06f/feee829b2 | 1/10/10 | rank | 1/4/4 | Other windows in the same club description outranked the requested aircraft lifecycle. |
| 13 | research-workshop-mixed-mr | 60cd30039/3870f1d5b | 1/8/8 | rank | 1/3/3 | Related workshop material displaced the writing activity. |
| 14 | research-workshop-native-mr | 60cd30039/3870f1d5b | 30/140/– | budget | 5/4/4 | Translation rendered a research cell as a room. The title and activity were split. |
| 25 | question-options-mixed-hi | 27300af8d/9f4df6e4b | 1/17/17 | rank | 1/3/3 | Exam terminology dominated the clause counting answer choices. |
| 26 | question-options-native-hi | 27300af8d/9f4df6e4b | 6/172/– | budget | 5/3/3 | The numeric section reference did not survive translation validation. Other exam titles displaced it. |
| 28 | law-publication-native-mr | 1f569f28a/0af95e25f | 8/100/– | budget | 5/4/4 | A brochure listing and the date embedded in the course row ranked separately. |
| 31 | hotel-bachelors-native-hi | 0eac26b7f/30ea50ca0 | 3/102/– | budget | 3/3/3 | The translated qualification changed parsed scope. Generic degree matches outranked duration. |
| 33 | hotel-masters-native-mr | bc7e1e52d/3e4ac1785 | 1/17/17 | rank | 1/5/5 | Exam topic matches displaced the explicit medium field. |
| 34 | hotel-masters-mixed-hi | bc7e1e52d/3e4ac1785 | 2/37/– | budget | 2/5/5 | The medium field competed with longer brochure windows. |
| 35 | ews-definition-roman-hi | f6aee890a/73460e9e6 | 1/75/– | budget | 1/3/3 | Category occurrences outranked the actual acronym definition. |
| 36 | ews-definition-mixed-mr | f6aee890a/73460e9e6 | 1/82/– | budget | 1/3/3 | The requested definition was buried among other category references. |
| 40 | speech-programme-native-hi | 0e89e9532/6e2d7665d | 3/17/17 | rank | 3/3/3 | The hospital, subject and course code belong to one row. The translated subject was imprecise. |
| 45 | border-domicile-native-hi | 7e0670c28/727509920 | –/–/– | candidate absent | 5/3/3 | The named scheme was not connected to its eligibility section in the pool. |
| 46 | border-domicile-roman-mr | 7e0670c28/727509920 | 3/17/17 | rank | 3/3/3 | Other sections of similarly named schemes displaced the boundary condition. |
| 47 | senior-merit-native-mr | ae6e52f18/a794ebcb9 | 13/–/– | candidate absent | 5/3/3 | The scheme title was present but the benefits section was absent. |
| 51 | scheduled-caste-freeship-roman-mr | 18092a6b3/cd51a6ebf | 1/10/10 | rank | 1/3/3 | Generic eligibility text outranked the clause naming the companion community. |
| 54 | sbc-course-limit-native-hi | a6b212037/64f0c76de | 6/–/– | candidate absent | 5/3/3 | The scheme heading was found but its course-count restriction was omitted from candidates. |
| 55 | nta-founder-mixed-mr | 72538fffb/34ff6e579 | 13/359/– | budget | 13/4/4 | Navigation and exam notices dominated the agency introduction. |
| 56 | nta-founder-native-mr | 72538fffb/34ff6e579 | 2/20/20 | rank | 2/3/3 | The ministry and founding action were outranked by generic institutional text. |
| 57 | site-policy-english | 210f35f8f/2a2a6fe18 | 3/8/8 | rank | 3/3/3 | Shared footer links outranked the requested policy sequence. |
| 58 | site-policy-roman-hi | 210f35f8f/2a2a6fe18 | 2/10/10 | rank | 2/3/3 | A repeated policy link did not identify the requested surrounding links. |
| 63 | documents-issue-year-roman-hi | 6401fa643/ebe11e611 | 3/37/– | budget | 3/3/3 | The publication year belongs to the specified application notice, distinct from the session year. |
| 65 | architecture-scores-roman-mr | 83fbdd607/fdc401bf4 | 3/11/11 | rank | 3/4/4 | Generic score announcements outranked the declaration linking two papers to programmes. |

Two forms of the trust-history question point to a common active but unverified parent. The screening check on the combined title, heading and parent triggers the multi-name rule. There is no independently permitted excerpt. That leaves no eligible answer window, even though an archive version exists. The local selector must not infer an answer from another source or year. Retrieval of an undated public window in other cases alone does not certify a current admission fact.

### Language audit

The language comparison below uses the original case IDs. The first two columns after the ID are reconstructed controls with the opening selector, identical screened positions and the previously saved query translations. Translated queries run alone only for this diagnostic. They never supply authoritative filters to the final selector. The next two columns are opening combined and final live ranks. Missing saved translations are left blank for the comparison. Rows marked unavailable have no saved approved English control. There is no silent substitution of a second language.

#### Hindi

| # | ID | Original only | English only | Opening combined | Frozen combined | Live view |
| --- | --- | --- | --- | --- | --- | --- |
| 3 | parent-trust-native-hi | –/–/– | –/–/– | –/–/– | –/–/– | two views |
| 12 | robotics-competition-native-hi | 1/2/2 | 1/1/1 | 1/2/2 | 1/2/2 | two views |
| 17 | startup-support-native-hi | 1/1/1 | 1/1/1 | 1/1/1 | 1/1/1 | two views |
| 26 | question-options-native-hi | 6/172/– | Unavailable | 6/172/– | 5/3/3 | two views |
| 31 | hotel-bachelors-native-hi | 3/102/– | 3/3/3 | 3/102/– | 3/3/3 | original |
| 40 | speech-programme-native-hi | 6/463/– | 1/1/1 | 3/17/17 | 3/3/3 | lexical only |
| 45 | border-domicile-native-hi | –/–/– | 5/11/11 | –/–/– | 5/3/3 | original |
| 54 | sbc-course-limit-native-hi | 6/–/– | 8/41/– | 6/–/– | 5/3/3 | original |
| 59 | identity-advisory-native-hi | 2/14/14 | 1/1/1 | 2/2/2 | 2/2/2 | two views |
| 68 | me-development-native-hi | 1/1/1 | –/–/– | 1/1/1 | 1/1/1 | structured |

#### Marathi

| # | ID | Original only | English only | Opening combined | Frozen combined | Live view |
| --- | --- | --- | --- | --- | --- | --- |
| 5 | naac-review-native-mr | –/–/– | 22/99/– | –/–/– | 5/3/3 | lexical only |
| 14 | research-workshop-native-mr | –/–/– | 23/84/– | 30/140/– | 5/4/4 | two views |
| 19 | sponsored-laboratory-native-mr | –/172/– | 1/1/1 | 2/2/2 | 2/2/2 | two views |
| 28 | law-publication-native-mr | 4/49/– | 8/38/– | 8/100/– | 5/4/4 | lexical only |
| 33 | hotel-masters-native-mr | 1/21/21 | 1/9/9 | 1/17/17 | 1/5/5 | lexical only |
| 42 | junior-merit-native-mr | 1/1/1 | Unavailable | 1/1/1 | 1/1/1 | original |
| 47 | senior-merit-native-mr | 25/–/– | 1/4/4 | 13/–/– | 5/3/3 | lexical only |
| 56 | nta-founder-native-mr | 19/276/– | 2/6/6 | 2/20/20 | 2/3/3 | two views |
| 61 | exam-city-abroad-native-mr | 3/109/– | 1/1/1 | 2/2/2 | 2/2/2 | two views |
| 70 | engineering-sanction-native-mr | 1/1/1 | 1/1/1 | 1/1/1 | 1/1/1 | structured |

Each native panel scored 5/10 document hits using the original view only and 6/9 on available English-only controls. The opening combined reference scored 6/10 in each. The cached historical validator discarded two translations. The section-number formatting in case 26 retains the numbers after canonicalisation. In case 42 a written grade became an added digit and the number check rejected it. The translated hotel query introduced a degree slot. Two scholarship translations inferred a scheme or a programme slot. These hints did not override the original constraints. The translation also rendered the accreditation acronym ambiguously, turned a research cell into a room and distorted a clinical subject. Original wording, official title, archive path and field agreement matter more than the translation alone.

The frozen Hindi panel contains four queries detected as Marathi, numbered 26, 40, 54 and 68. The evaluator retained their supplied labels and all denominators. Native Hindi results describe this panel and do not establish language-pure generalisation.

### Control panels and generalisation

Each row compares identical questions within a panel. The score order is **document Recall@30 / document Hit@5 / candidate / package / passage Hit@5**. The last two columns show individual changes at the passage cutoff. More detailed changes for every metric appear in the analysis ledger.

| Panel | Opening | Final live | Gained P5 | Lost P5 |
| --- | --- | --- | --- | --- |
| Engineering 70 | 64 / 58 / 63 / 53 / 42 | 66 / 65 / 68 / 68 / 68 | institution-mission-english, institution-mission-roman-hi, naac-review-native-mr, aircraft-design-roman-mr, research-workshop-mixed-mr, research-workshop-native-mr, question-options-mixed-hi, question-options-native-hi, law-publication-native-mr, hotel-bachelors-native-hi, hotel-masters-native-mr, hotel-masters-mixed-hi, ews-definition-roman-hi, ews-definition-mixed-mr, speech-programme-native-hi, border-domicile-native-hi, border-domicile-roman-mr, senior-merit-native-mr, scheduled-caste-freeship-roman-mr, sbc-course-limit-native-hi, nta-founder-mixed-mr, nta-founder-native-mr, site-policy-english, site-policy-roman-hi, documents-issue-year-roman-hi, architecture-scores-roman-mr | none |
| Original 70 | 67 / 66 / 68 / 67 / 64 | 67 / 66 / 68 / 67 / 64 | none | none |
| Older 70 | 70 / 67 / 69 / 69 / 64 | 70 / 67 / 69 / 69 / 64 | none | none |
| Pilot 42 | 41 / 40 / 40 / 40 / 39 | 41 / 40 / 40 / 40 / 39 | none | none |
| Exposed 14 | 12 / 11 / 13 / 9 / 8 | 12 / 11 / 13 / 10 / 7 | none | unused-04 |
| Newer 14 | 13 / 10 / 13 / 9 / 5 | 13 / 10 / 13 / 8 / 4 | none | clause-06 |

| Panel | English | Native HI | Native MR | Roman HI | Roman MR | Mixed HI | Mixed MR |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Engineering 70 | 9/10 | 9/10 | 10/10 | 9/10 | 9/10 | 10/10 | 9/10 |
| Original 70 | 10/10 | 8/10 | 10/10 | 9/10 | 10/10 | 10/10 | 9/10 |
| Older 70 | 10/10 | 8/10 | 10/10 | 10/10 | 10/10 | 9/10 | 10/10 |
| Pilot 42 | 5/6 | 6/6 | 6/6 | 6/6 | 6/6 | 5/6 | 6/6 |
| Exposed 14 | 2/2 | 1/2 | 1/2 | 2/2 | 2/2 | 2/2 | 1/2 |
| Newer 14 | 1/2 | 1/2 | 2/2 | 1/2 | 1/2 | 2/2 | 2/2 |

Both 14-question diagnostics were formerly unused versions and have since been exposed. Only the final locked candidate ran on them in this campaign. There was no tuning on their outcomes. Each has two examples per form from MMCOE, MahaDBT and CET. Issuing authorities, topic families and some language patterns overlap. The newer panel has ten scholarship cases and no NTA or FRA coverage. These are separate diagnostics, with no rescaling, independent authorship claim or combined qualification score.

**Exposed 14 remaining misses** — unused-02 (budget, position 289), unused-04 (order, position 7), unused-06 (order, position 7), unused-07 (no_verified_evidence), unused-09 (budget, position 55), unused-10 (order, position 10), unused-11 (budget, position 65).

**Newer 14 remaining misses** — clause-01 (budget, position 36), clause-02 (budget, position 218), clause-04 (order, position 10), clause-05 (order, position 21), clause-06 (order, position 6), clause-07 (order, position 18), clause-08 (budget, position 28), clause-09 (budget, position 70), clause-11 (budget, position 62), clause-12 (not retrieved).

### Regression boundaries and applicable criteria

All 70-question panels retain the 67 / 63 / 67 / 67 / 63 aggregate thresholds and 9/10 document hits in every form. The pilot retains 40 / 38 / 40 / 40 / 36. The targeted work covers only engineering packaging, passage rank and native document rank. The original and older panels are controls, and their existing language shortfalls remain visible.

| Panel | Open gates from the original rubric | Median ms | P95 ms |
| --- | --- | --- | --- |
| Engineering 70 | doc30 | 392.12 | 1471.67 |
| Original 70 | each_form_doc5 | 421.7 | 1647.26 |
| Older 70 | each_form_doc5 | 372.9 | 1335.18 |
| Pilot 42 | none | 387.62 | 1673.07 |
| Exposed 14 | Diagnostic only | 562.84 | 1374.17 |
| Newer 14 | Diagnostic only | 394.48 | 1389.29 |

### Protected checks and checkpoint

Opening database fingerprints matched 246 facts, six documentary facts, 19,355 chunks and vectors. All 18,953 supplementary representations matched the manifest. Protected numerical, safety and citation ledgers matched the unchanged backend, scoring 35/35, 21/21 and 220/220. C092 remains a separate supporting-source failure at 135/136. Local checks included pytest for backend and Stage 3, live archive and disposable PostgreSQL integration, npm test, browser smoke and Ruff. Both targeted document tie-break checks passed. The final software checks are recorded below.

See [paired analysis](../../benchmarks/phase7-stage3c/focus-analysis.json) and [live panels](../../benchmarks/phase7-stage3c/focus-panels.json).

### Reliability verification and recovery

The [first attempt](../../benchmarks/phase7-stage3c/focus-results.json) completed the seven workload lanes but lost database connectivity during the application checks. PostgreSQL connection acquisition timed out. The cause of lost connectivity is unconfirmed. There were 302 failed connection attempts and 75 failed cases. The private selector reported no service errors. Failed control workloads cannot qualify latency.

The [recovery ledger](../../benchmarks/phase7-stage3c/focus-recovery.json) retains all 57 sequential results byte-for-byte at the record level. It repeats only the four affected lanes after checking database readiness, the archive fingerprint and frozen identity. This is a checkpoint-resumed workload across two sessions. The one successful case from the first single-user lane was repeated with that entire lane. There is no per-case best-of selection. The initial 280 panel rows and both 14-case source diagnostics were verified against saved ledgers and never resampled.

| Lane | First pass | Recovery pass | Retrieval P95 ms | Control P95 ms | Statement timeouts | Connection failures | Service errors | Signature differences | Checked out |
|---|---|---|---|---|---|---|---|---|---|
| sequential-1 | 19/19 | 19/19 | 735.36 | 6080.39 | 0 | 0 | 0 | 0 | 0 |
| sequential-2 | 19/19 | 19/19 | 887.79 | 8893.49 | 0 | 0 | 0 | 0 | 0 |
| sequential-3 | 19/19 | 19/19 | 823.47 | 5645.36 | 0 | 0 | 0 | 0 | 0 |
| users-1 | 1/19 | 19/19 | 755.35 | 7088.04 | 0 | 0 | 0 | 0 | 0 |
| users-3 | 0/19 | 19/19 | 1123.35 | 14467.48 | 0 | 0 | 0 | 0 | 0 |
| users-5a | 0/19 | 19/19 | 2522.74 | 21603.93 | 0 | 0 | 0 | 0 | 0 |
| users-5b | 0/19 | 19/19 | 2012.76 | 24741.92 | 0 | 0 | 0 | 0 | 0 |
| Combined | 58/133 | 133/133 | 1103.45 | 15258.53 | 0 | 0 | 0 | 0 | 0 |

Retrieval includes all active local translation and ranking. The pooled inclusive P95 is calculated from individual durations. Retrieval P95 exceeded two seconds in users-5a, users-5b. The application control is separate from selector timing. The recovered workload recorded 0 pool timeouts, 0 retrieval deadline events and 0 selector error entries. The deliberate sleep produced SQLSTATE 57014 under the preserved two-second PostgreSQL statement limit. The next verified lookup succeeded. No connections remained checked out.

### Closing checks

Fresh verification passed 405 non-integration tests, 28 live archive tests, five disposable PostgreSQL tests, 10 frontend tests, browser smoke, Ruff lint and format checks. An existing Starlette TestClient deprecation warning remains. The temporary database was removed. The unchanged protected ledgers were rechecked, including 70/70 focused numerical checks and 91/91 component numerical checks. C092 remains separate. All 43 historical privacy flags were checked again. All 280 scored requests had zero automated privacy or explicit scope conflicts. Closing database and provenance fingerprints matched the opening snapshot. No stored vectors or corpus were modified.

Stage 3 remains open. The engineering target gains do not remove the document Recall@30 miss, the original and older native Hindi shortfalls or the unfamiliar-source regressions. Independent qualification is outstanding. The private route remains unpromoted.

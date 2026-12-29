# Phase 7 Stage 4 — Official archive provenance and frozen benchmark audit

Private development replay from 95ca466. Stage 4 remains open. No public application changes, review status writes, paid inference, Stage 3 promotion or Stage 5 work. The run name "verified" identifies the final test configuration only. It confers no factual approval.

## Paired results

The dataset digest is checked against the original component run. All 280 IDs, prompt hashes and expected version hashes match the prior run. No previously passing case or scored subcheck failed. The initial development replay (review.jsonl) recovered 11 and 25 for 35/70. The final replay (verified.jsonl) additionally recovered 40. The original literal evaluator remains unchanged.

| Metric | Opening | Final |
|---|---:|---:|
| Strict grounding | 33/70 | 36/70 |
| Expected source cited | 51/70 | 53/70 |
| Intent | 67/70 | 67/70 |
| Parameters | 65/70 | 65/70 |
| Behaviour | 70/70 | 70/70 |
| Combined | 235/280 | 238/280 |
| Grounding language, form, citation references and boundary, each | 70/70 | 70/70 |
| Numeric / citation references / source boundary | 91/91, 210/210, 210/210 | unchanged |

## What changed and what remains

- Clause selection. Retain consecutive complete lines from a screened preview with separate table citations. 25 recovered. 01, 07, 22, 23, 35, 41, 42, 45, 50, 55, 56, 67 still have the literal in the retrieved pool but outside the bounded response. A page locator does not generally identify a particular event or row. Do not append every row.
- Resolution. Offer paths only for matching named headings in the requested year on distinct institutional paths. 22 now cites the required edition, still misses its literal. 05, 17, 27, 28, 31, 33, 34, 47 remain ambiguous. Department, edition or programme clarification is needed. 28 and 34 also have restricted row matches.
- Hierarchical retrieval. When an exact section duplicates the document title, inspect a bounded second read for unsectioned tables of the same active edition. Recheck the resolved host. 11 recovered. 03, 12, 36, 43, 65 still lack the literal in the selected safe pool. The full archive has matches outside those previews. 11 and 25 are matches among labelled alternatives, not unique source resolution.
- Disclosure. Keep source-level and row-level restrictions on both reads. 38, 44, 49, 52, 58, 59 have no disclosable selected row. Retain abstention until an eligible public extract is reviewed. No student records released to recover a label.
- Applicability. Time-specific alternatives require compatible title, filename and year. 20 expects a 2024–25 title on a 2025–26 filename. 37 conflicts with course scope. No year or course override.
- Scope. Recognise an explicit Roman Marathi page-location phrase for a distinct section and parent, leaving the original text for the normal safety checks. 40 recovered. 68 is a generic browser instruction without a distinct resource and its matched rows failed the conservative safety screen.

## Evidence and benchmark limitations

provenance.json records only redacted results for 70 distinct active versions. All 70 original and available final URLs passed the local official-host check. All 70 extracted files matched stored hashes and all 70 expected literals occurred within active chunks. 68 original files matched their content-addressed filenames. 06 and 12 have no raw path. No live republication or verification of current admissions validity was attempted. The two latter versions remain partially verified and the other 68 unverified. All final grounding citation links matched active official evidence in the separate post-run audit.

The conservative whole-chunk screen found at least one unrestricted literal match for 59/70. Nine remaining misses and two passing cases (09, 63) lacked such a whole-chunk match. The existing renderer can cite safe headings separately. A targeted in-memory replay confirmed both matching excerpts were the section heading alone and passed the disclosure and contact filters. The screen alone does not establish a privacy leak or make any passage safe for release.

Only 9/70 questions contain their expected literal verbatim after folding. This measures wording overlap, not semantic correctness. Identical questions 33/47 and 38/59 require different versions. Obtain independent review of these labels, the disclosure conflicts and the desired section or row. Keep task completion and factual support separate from literal grading. No semantic credit awarded.

## Verification

Run provenance.py and replay.py review, then replay.py verified, guard.py verified and concurrency.py verified from benchmarks/phase7-stage4 with backend and that benchmark directory on PYTHONPATH. Use clause_audit.main("clauses","verified") for the paired audit. Runners expect absent output files and the existing local archive. Preserve first attempts. The focused Stage 4 pytest suite passed 36/36. Ruff passed.

Grounding P95 retrieval/service increased from 574.06/585.37 ms to 758.72/766.77 ms. All 210 answers increased from 160.06/170.11 ms to 255.63/277.27 ms. These are local in-process runs and the machine also ran focused checks during replay. They do not isolate the cost of the change.

Protected Phase 2 retrieval 30/30 and exact 13/13, Phase 3 154/154, Phase 4 140/140 and held-out 70/70, numbers 35/35, citations 220/220, safety 21/21 and focused 18/18. Fingerprints matched including 246 facts, 19,355 chunks and vectors. Six verified documentary facts retained.

Five-worker retrieval/service P95 in ms for all answers was 545.26/554.86 and 473.29/483.99. Grounding was 1003.47/1011.29 and 994.49/1001.90. No execution failures, errors, drift or checked-out connections remained. The two-call hybrid subset alone exceeded two seconds P95 in both runs (2067.25 and 2160.33 ms). Statement timeout stayed at two seconds.

Stage 3 remains separately open for engineering Recall@30 66/70, two native Hindi panels 8/10, retrieval P95 2.401/2.460/2.408 seconds, C092 135/136 and independent source verification.

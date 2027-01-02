# Phase 7 Stage 4 — private archive evidence and navigation

**Keep Stage 4 open.** This experiment changes only the private offline candidate. It does not replace the public chatbot or the reference reader. There was no hosted inference or new data collection. API expenditure was US$0.

## Same frozen 70 requests

The scorer checks the exact archived version and locator, then looks for the sampled literal in a block with the matching citation. The grounding and literal totals coincide here because every literal pass also met the other checks. These columns overlap.

| Candidate | Strict grounding | Literal match | Exact supporting source |
|---|---:|---:|---:|
| Earlier reader, d351b2f | 38/70 | 38/70 | 53/70 |
| Starting section4, fc84b51 | 21/70 | 21/70 | 53/70 |
| First private revision | 27/70 | 27/70 | 55/70 |
| Final private revision | 30/70 | 30/70 | 55/70 |

The [first replay](../../benchmarks/phase7-stage4/grounded-revised.json) and [final replay](../../benchmarks/phase7-stage4/grounded-final.json) retain de-identified results. The intermediate run printed 29/70, 29/70 and 55/70 before an exclusive file creation check prevented overwriting the first review packet. It has no saved ballots. The final run used a separate directory. These are development results on an exposed set.

* Against section4, cases 07, 30, 32, 33, 42, 46, 47, 54 and 66 gained both grounding and literal credit. Cases 33 and 54 gained exact-source credit. No check lost a pass. All other checks on this panel and every actual response status were unchanged. Unrelated suites were outside this run.
* Against reader, 33 and 54 gained all three checks. The literal and grounding losses were 04, 05, 08, 11, 24, 26, 39, 53, 69 and 70. These were already losses in section4. Four involved earlier roster disclosures (08, 26, 69, 70) and now have title pointers only. The remaining six involved excerpts omitted from a timetable, planners, portal, departmental agreement page or minutes. The higher reader score remains unrecovered.
* Two pairs repeat a question with different keys. The same response to 33 and 47 cites the direct department page and its matching archived redirect. The same protected spreadsheet stays withheld in 38 and 59.

## What changed

The [private selector](../../benchmarks/phase7-stage4/grounded.py) retains a second archive citation only when a stored redirect has a single matching identity and both active records have the same document, department path, authority, title, year, review tier, chunk, content and locator. The bounded SQL read rehydrates the historical citation and rechecks disclosure. Each quoted continuation has its own reference. A navigation index can use the actual course entries and document page numbers, public programme labels without intake figures, or a matching title-page heading. Unlabelled department tables require the requested full title and a complete screened row. No new admission facts are inferred.

The [replay](../../benchmarks/phase7-stage4/grounded_check.py) checked the fixture digest, question and version hashes, then checked each citation against the retrieved row. Across 70 cases there were 175 excerpt and 28 title bindings, counting repeated references. 201 bindings were UNVERIFIED and two PARTIALLY_VERIFIED. A matching location grants no new verification status or authority for current admissions. There was no fresh official-source qualification.

## Remaining strict misses

| Cases | Reason |
|---|---|
| 01, 11, 22, 23, 35, 41, 50, 55 | Department or historical page located. The particular event, organisation or body text was not specified or selected. |
| 03, 12, 65 | The prior bounded search did not contain the sampled clause. A matching publication title alone cannot establish it. |
| 04, 05, 24, 39, 53, 56, 67 | File, portal or index located. The sampled line was not part of the selected navigation evidence. |
| 08, 26, 27, 31, 60, 69, 70 | Title pointers or public alternatives only. Personal lists, respondent content and damaged text were not restored. |
| 20, 21, 36, 37, 43 | Edition conflict, unclear publication identity or programme restriction. No substitution of a wrong year or programme. |
| 28, 34, 38, 44, 49, 52, 58, 59 | No eligible replacement for the keyed internship record. A department heading cannot verify an individual workbook. |
| 48 | Cross-department redirect rejected. |
| 68 | The interface label does not identify a document. |

The first four rows comprise 25 cases with the exact source and no literal. The last four comprise 15 missing exact sources, ten of which also failed the unchanged status expectation. The [previous investigation](PHASE_7_STAGE_4_SECTION.md) records source-level details. No sampled line was appended just for a score.

## Separate blind AI review

Two independently shuffled local packets contained 68 distinct question–response pairs. The reviewers saw the returned answer, citation details and archive review tiers, with no strict labels or scores. A third reviewer assessed eight disputed pairs without the earlier votes. [Decisions](../../benchmarks/phase7-stage4/grounded-ai.json) follow the existing six-field rubric. Only disputed fields use the third vote. Each duplicate response receives the same decision. This is AI assessment of displayed support and task fit. There was no human approval, independent verification of the publications or new holdout.

| On the 70 questions | Semantic pass | Fail | Unresolved |
|---|---:|---:|---:|
| Claim support alone | 68 | 0 | 2 |
| All six review fields | 58 | 6 | 6 |
| All six among 40 strict misses | 32 | 4 | 4 |
| All six among 30 strict passes | 26 | 2 | 2 |

The full review passed 56/68 distinct answers. The claim-support count includes eight responses without a cited claim, such as a clarification. It cannot be used as 68 verified answers or as a replacement for 55 exact-source matches. All 70 passed privacy review. There is no semantic override of a literal or source check. Among the strict misses, 19 of 25 with the expected source and 13 of 15 without it passed all six fields.

* Semantic failures on strict misses were 21 and 37 (the requested brochure was not located and the stated scope or edition objection was not adequately explained), 22 (unclear archive choice) and 56 (damaged FAQ spacing). Cases 23, 27, 35 and 55 have unresolved edition labels.
* Strict passes included 17 (department mismatch in outcomes) and 54 (the correct destination and its redirect were described as separate choices) with semantic failures, and 25 and 45 with unresolved event years. This is why the two measures must remain separate.

## Verification

The focused suite passed 137 tests. Ruff checks and formatting passed. The replay used the existing PostgreSQL volume and retained the existing two-second statement timeout. No Stage 3 selector, public code, scorer or fixture was modified. No claims are made about other panels, production readiness or independent generalisation.

From the repository root with the existing local services and virtual environment, the following commands run the focused checks and reproduce the final evaluation in a fresh ignored directory. The replay refuses to overwrite previous outputs. The original evaluation used the same script without the replay flag to capture the committed results. Local review packets, raw votes and excerpts are excluded from Git.

```powershell
$env:PYTHONUTF8='1'
$env:PYTHONPATH='backend;benchmarks/phase7-stage4'
$env:POSTGRES_HOST='127.0.0.1'
$env:POSTGRES_PORT='5432'
$env:OMP_NUM_THREADS='1'
$env:OMP_WAIT_POLICY='PASSIVE'
$py='.venv/Scripts/python.exe'
$b='benchmarks/phase7-stage4'
& $py -m pytest -q $b/test_grounded.py $b/test_section4.py $b/test_lineage.py $b/test_bound_nav.py $b/test_reader.py $b/test_guide.py $b/test_precise.py $b/test_directory_nav.py $b/test_locator.py
& $py $b/grounded_check.py --replay
```

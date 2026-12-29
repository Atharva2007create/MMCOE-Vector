# Phase 7 Stage 4 — Official directory alternatives

Private experiment based on 4fb5c91. No public integration, hosted inference, source changes, fixture changes or Stage 5 work. The same exposed development panels were compared by case ID, question hash and expected version. No previously passing individual check was lost. This is not independent qualification.

| Frozen check | title_scope | directory |
|---|---:|---:|
| Strict grounding and literal claim | 33/70 | 35/70 |
| Required source | 49/70 | 52/70 |
| Expected grounding status | 53/70 | 56/70 |
| Parameter scenarios | 65/70 | 65/70 |
| Intent | 70/70 | 70/70 |
| Conversation | 70/70 | 70/70 |
| Combined four panels | 238/280 | 240/280 |

The previous list omitted directories mixing an institutional landing page, undergraduate departments and postgraduate programmes. When entries share the requested title and heading, the private selector now labels up to twelve distinct official paths. Dated council and committee file alternatives require matching filename stems, distinct month labels and no year selection. Labels do not establish an academic cycle. A short multi-chunk section can now include a second separately cited preview within the existing per-option budget. The exploratory adjacent table row variant produced no additional strict wins and was discarded.

Cases 17 and 47 gained strict passes. Cases 17, 27 and 31 gained both status and source. These are alternatives, not unique disambiguations. Case 33 has the same question as 47 and a different expected path. Its extra preview did not change its score. These five were the only cases with changed claim hashes. The candidate must remain private pending further review of alternative lists, including usability of the longest list.

## Remaining misses

The 35 grounding misses partition as follows. The source and status counters overlap them.

- 17 cited the required source without the scored literal. Cases 01, 07, 22, 23, 27, 31, 35, 41, 42, 50, 55, 56, 60 and 67 had a matching string in the pool. Cases 03, 12 and 65 lacked it in the screened pool. A page request does not always identify the labelled fact. Case 60 retains the screened form heading. Case 65 must not expose a personal row. Do not infer correctness from source identity alone.
- Four answered with a different version or path. Case 20 requests a different cycle from the label. Cases 33, 48 and 54 have alias or redirect issues. The alias was not reinstated.
- Fourteen missed both status and source. Clarifications remain for ambiguous resources or unsupported cycles and courses (05, 21, 28, 34, 36, 43). Unavailable cases are 37 (scope) and 38, 44, 49, 52, 58, 59 (restricted records). Case 68 lacks an identifiable in-scope resource.
- Five separate parameter cases (21, 28, 35, 42, 49) correctly extracted the seat in the current turn, supplied the expected number and supporting source, and withheld the seat from retained context. Meeting the existing context expectation would require retaining a protected field. No privacy exception was added.

The active-row quotation audit confirmed all quoted spans in 56/56 cited responses. Fourteen had no citation. This checks textual support, not semantic completeness. The expected records remain 68 unverified and two partially verified. Official hosting alone does not approve an archive for current admissions.

## Local verification

| Retrieval P95 in ms | Before | After |
|---|---:|---:|
| Single worker, grounding | 632.41 | 704.20 |
| Five workers, grounding | 1170.77 / 1127.32 | 1021.22 / 1299.68 |
| Five workers, all answers | 688.99 / 770.79 | 793.85 / 893.92 |
| Five workers, hybrid operations | 549.39 / 490.22 | 503.90 / 625.68 |

Both runs remained below two seconds with zero service errors, logged execution failures, drift or checked-out connections afterward. Overall retrieval slowed in both runs. The hybrid sample remains just two calls per run. Timings are for local service instances with a prepared model, excluding network transport. After timing, the committee notice was clarified and temporary preview references were cleared after each list and small-list redirect and PG label handling was tightened. The final 70-case quotation replay checked the same hashes and grades after that cleanup.

Protected checks were run before those final list safeguards. Phase 2 retrieval 30/30 and exact 13/13, Phase 3 154/154, Phase 4 140/140 and held-out 70/70, numeric 35/35, citations 220/220, safety 21/21 and focused 18/18 remained unchanged. Database fingerprints matched. Two initial synthetic list tests found the legacy fallback was selected too early for small mixed lists. After correction, 175 selected tests passed, 30 integration tests were deselected and Ruff passed.

Reproduce from the repository root in a clean result location with the pinned local database and encoder. Put backend and benchmarks/phase7-stage4 on PYTHONPATH. Use replay.py directory, clause_audit.main("title_scope","directory"), concurrency.py directory, guard.py directory and directory_check.py. Results use exclusive creation. The audit compares the previous candidate by ID. The JSONL before flag refers to the historic paired baseline.

Stage 4 remains open. No independent semantic regrading, threshold changes or public deployment. Stage 3 remains separately open.

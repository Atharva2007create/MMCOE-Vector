# Phase 7 Stage 4 — Intent coverage and concurrent search

Paired against e7b0a39 (edition_final). Same exposed development questions, expected versions and scorer. The shared intent classifier now recognizes explicit college comparisons, live admission information and personalised multi-constraint guidance. The title_scope retrieval experiment is private. The public route selection is unchanged. Local inference only, US$0.

| Frozen check | Before | After |
|---|---:|---:|
| Intent | 67/70 | 70/70 |
| Parameter scenarios | 65/70 | 65/70 |
| Conversation | 70/70 | 70/70 |
| Strict grounding | 33/70 | 33/70 |
| Required source | 49/70 | 49/70 |
| Combined four panels | 235/280 | 238/280 |

Only intent-42, intent-46 and intent-47 changed outcome. No check was lost. Claim and citation hashes, status and retained field names were unchanged across all answer cases. The five parameter failures (21, 28, 35, 42, 49) remain privacy exclusions. The 37 strict grounding misses remain. The version audit still reports 68 unverified and two partially verified expected records. Archive navigation grants no new authority for admissions claims.

## Performance

The explicit institutional page request incurred two broad hybrid searches over thousands of lexical matches. A trial sharing the local encoder and caching ranks within one response still had hybrid P95 of 2141.83 and 3740.01 ms. The latency-prefixed artifacts preserve this rejected trial. The rank cache was removed.

The selected private runtime shares the single-thread encoder across workers. For eligible page navigation it resolves a named title using the existing directory, applicability and edition rules, then constrains hybrid search by version, source and review status. Ambiguous or ineligible matches get ordinary lookup. The existing evidence and privacy checks still apply. Directory resolution is charged to retrieval. The PostgreSQL statement timeout remains two seconds.

| Inclusive P95, milliseconds | Before | After |
|---|---:|---:|
| Single worker, all retrieval | 401.63 | 300.18 |
| Single worker, grounding retrieval | 677.25 | 632.41 |
| Five workers, all retrieval | 835.88 / 902.57 | 688.99 / 770.79 |
| Five workers, grounding retrieval | 3032.36 / 1579.33 | 1170.77 / 1127.32 |
| Five workers, all service | 865.30 / 923.84 | 711.94 / 783.78 |
| Five workers, grounding service | 3040.82 / 1592.54 | 1178.21 / 1141.46 |
| Hybrid operations | 2460.51 / 3471.61 | 549.39 / 490.22 |

Each five-worker run covers 280 scenarios including 210 timed answer cases. No retrieval exceeded two seconds in either final run. Zero service errors, execution failures, output drift or connections left checked out. The two hybrid operations per run came from one question. Its full retrieval took 926.12 and 866.84 ms. Broader hybrid performance remains unproven. Model preparation outside the request timer took 3090.67 ms cold and 0.02 ms on reuse. These are local, ready-process measurements, with no cold-start SLA claim.

## Verification

172 selected tests passed (30 integration cases deselected), Ruff passed and all seven live database edition controls passed against the prior response hashes. Reproduce in a separate result directory using the same environment as the edition report with label title_scope for replay.py, concurrency.py and guard.py. Run clause_audit.main("edition_final", "title_scope"). The JSONL before flag refers to the original paired fixture. Use the audit file for the immediate comparison.

Protected results stayed at Phase 2 retrieval 30/30 and exact 13/13, Phase 3 154/154, Phase 4 140/140 and held-out 70/70, numeric 35/35, citations 220/220, safety 21/21 and focused checks 18/18. Database fingerprints matched, with 246 facts, six reviewed documentary facts, 19,355 chunks and 19,355 vectors.

Stage 4 remains open. Stage 3 recall, Hindi, performance, C092 and independent transfer issues remain separate. No promotion or Stage 5 work.

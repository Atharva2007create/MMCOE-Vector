# Phase 7 Stage 2 — PostgreSQL stability and retrieval execution reliability

## Scope and opening checkpoint

Stage 2 started on clean `master` at `4b07aac15e9eb17a2eb6c47e487fa9e510b3984a`, matching GitHub. All four opening workflow jobs passed. Stage 1 had already signed off 21/21 fresh qualification cases and 12/12 private application cases across initial execution and targeted replay. Stage 2 used the deterministic application route and spent US$0 on inference. [Opening CI](https://github.com/Atharva2007create/MMCOE-Vector/actions/runs/50449633041) · [Stage 1 report](PHASE_7_STAGE_1_GROQ_GROUNDING_RETEST_REPORT.md)

At opening, the frontend, backend readiness check and PostgreSQL were reachable. PostgreSQL was 17.12, pgvector was 0.8.7 and Alembic was at `0005_documentary_facts`. Docker Desktop denied this session access to its engine pipe. The owner verified three healthy containers, zero container restarts and no OOM kills in normal PowerShell. PostgreSQL logs showed a clean December 15 shutdown, a successful December 19 startup and repeated historical statement cancellations during retrieval.

## Confirmed failure mechanisms

1. **Broad keyword ranking exceeded the PostgreSQL statement limit.** The historical traces recorded four PostgreSQL `57014` events. A targeted replay on the opening code reproduced two cancellations on `grounding-37`, at 2,014 and 2,011 ms. The GIN index found 9,540 text hits. The plan joined evidence eligibility, which produced roughly 19,356 chunk IDs, to wide vectors, spilled the hash to temporary storage and ranked the surviving hits in one statement. The original diagnostic plan took 1,481.5 ms in one quiet sample and wrote 932 temporary blocks. Slower read-only trials crossed two seconds. The GIN itself was working.
2. **Metadata passage scoring was a separate load-sensitive bottleneck.** Ranking body and section vectors across every eligible document consumed more than two seconds on concurrent calls after keyword batching was in place. The three-user intermediate run reproduced one metadata cancellation. The five-user run reproduced four. The recorded failures were in the metadata statement after the keyword result had already returned. The final query shortlists the highest-scoring eligible documents and ranks passages only from versions that can win.
3. **Chat retrieval could require two PostgreSQL connections for one request.** The conversation write transaction held one connection while evidence retrieval tried to check out a second. A controlled one-connection test reproduced pool acquisition failure. The parent transaction recovered after release. This establishes a pool deadlock risk under saturation. The historical logs identify PostgreSQL statement cancellations as the reproduced cause of the archived incidents.
4. **Missing evidence and retrieval rank are independent of execution health.** A successful retriever can return zero results or return results without the required support. A successful database call may still lead to an abstention. Earlier network outages have no conclusive resource trace. The observed restart history, OOM flags and sample memory readings provide no support for an OOM explanation.

## Corrections

- Broad keyword lookup uses the same all-word and any-word queries, GIN membership, evidence predicates and PostgreSQL ranking. It joins only IDs during eligibility, computes `ts_rank_cd` in groups of at most 1,024 candidates, and uses PostgreSQL to merge with the original exact-match, score and chunk ID order. When exact matches fill the limit, partial matches cannot win. Selectively scoped keyword, vector and pinned-document retrieval retain their existing scoring and citation rules.
- Metadata paths and labels are normalized once. The query determines each document’s best eligible title score and its shortlist position before calculating expensive passage scores. It preserves the original authority multiplier, passage ranking and page, row and ID ordering.
- Chat retrieval borrows its conversation connection inside a savepoint. Success and failure both clear read-local settings. A cancelled query rolls back to the savepoint. A lost borrowed connection fails the parent transaction. Standalone reads can retry once after a transient connection failure within the remaining budget. Cancellation, lock timeout, pool timeout and missing evidence do not trigger a retry.
- The pool is capped at six with no overflow and keeps pre-ping enabled. Acquisition and connection establishment retain their two-second settings. The PostgreSQL statement timeout remains 2,000 ms. Only retrieval takes a 1,000 ms local lock timeout. Retrieval receives a 16-second operation budget within a 48-second request window, inside the frontend’s 65-second timeout. Remaining operation time caps the per-statement limit near the deadline. The window applies to evidence reads, while frontend timeout still limits the client request.
- Structured logs record an opaque correlation ID, retrieval method, acquisition and statement durations, candidate and result counts, SQLSTATE, timeout category, retry count and final status. They exclude request text, parameters, records and credentials. The read-only statement-level diagnostics follow PostgreSQL’s documented buffer and cancellation reporting. [EXPLAIN and buffers](https://www.postgresql.org/docs/17/using-explain.html) · [PostgreSQL error codes](https://www.postgresql.org/docs/17/errcodes-appendix.html) · [Session timeouts](https://www.postgresql.org/docs/17/runtime-config-client.html) · [SQLAlchemy pooling](https://docs.sqlalchemy.org/en/20/core/pooling.html)

## Observed Docker resources

The opening readings were point-in-time snapshots. The five later readings came from the owner’s PowerShell during reliability remediation. The peak is the largest sampled value, and represents the observed window.

| Container | Opening CPU / memory | Sample median CPU / memory | Sample maximum CPU / memory |
| --- | ---: | ---: | ---: |
| PostgreSQL | 0.01% / 143 MiB | 90.27% / 230.2 MiB | 107.01% / 233.3 MiB |
| Backend | 8.85% / 148.9 MiB | 8.84% / 165.0 MiB | 79.00% / 177.7 MiB |
| Frontend | 49.96% / 314 MiB | 0.02% / 336.8 MiB | 52.34% / 357.8 MiB |

The Docker allocation was 7.382 GiB across all supplied readings. PostgreSQL load increased during retrieval. Sampled memory stayed well below the allocation. Worker counts and Docker allocation were kept at the opening settings.

## Execution-plan validation

The controlled plan comparisons used the same archive snapshot and original scoring. Six keyword probes returned identical ordered IDs. The official library version restriction returned results from its actual active version. The metadata comparison returned the same 30 ordered IDs. Times below are server execution times from the paired read-only plan probe.

| Probe | Before, one statement | After, total across statements | After, longest statement |
| --- | ---: | ---: | ---: |
| Broad keyword, documents-36 | 780.0 ms | 742.5 ms | 165.1 ms |
| Broad keyword, grounding-12 | 1,245.9 ms | 1,632.2 ms | 201.3 ms |
| Broad keyword, grounding-37 | 1,807.9 ms | 2,951.2 ms | 431.9 ms |
| Metadata, grounding-12 | 880.1 ms | 358.8 ms | 358.8 ms |

Keyword batching shortens the longest statement. Total server time can increase on broad matches. That trade-off keeps work inside the two-second statement deadline. The five previously unavailable synthetic cases took 6.70 s median and 8.85 s P95 in the opening replay, and 4.35 s median and 6.23 s P95 in the first final reliability run. The P95 from this five-case comparison is descriptive. Raw plans retain buffer and temporary-block counts.

## Reliability and concurrency

All six runs completed their first attempt, with no differences in the results for repeated inputs. Each run completed all 24 database retrieval operations, including valid empty or unavailable-year outcomes. There were zero unexpected cancellations, service errors, connection failures, pool timeouts or checked-out connections left after any run.

| Run | Cases | Median case time | P95 case time | Maximum case time | Peak checked-out connections |
| --- | ---: | ---: | ---: | ---: | ---: |
| Sequential 1 | 19/19 | 0.12 s | 5.07 s | 6.55 s | 1 |
| Sequential 2 | 19/19 | 0.11 s | 7.04 s | 9.13 s | 1 |
| Sequential 3 | 19/19 | 0.14 s | 5.31 s | 7.42 s | 1 |
| 1 user | 19/19 | 0.14 s | 6.10 s | 9.05 s | 1 |
| 3 users | 19/19 | 0.18 s | 13.83 s | 16.48 s | 3 |
| 5 users | 19/19 | 0.43 s | 23.58 s | 26.74 s | 5 |

The multi-user harness runs the application service concurrently against the live PostgreSQL archive. The deliberate recovery test separately cancels a statement in a borrowed chat transaction and terminates one isolated test database connection. It confirms the parent transaction remains usable after cancellation, the standalone read can reconnect once, and both paths return their connections.

## Exposed component benchmark

The same locked 350 cases and scoring ran in full. All 330 normal retrieval calls and all 140 wide diagnostic calls completed. The normal calls took 722 ms median and 1,540 ms P95. Across both paths the median was 851 ms and P95 was 1,988 ms. These are retrieval-operation times. The reliability table measures complete cases, which may run multiple retrievals. Five historically unavailable answers fell to zero. There were zero PostgreSQL cancellations, connection failures, unexpected service errors or infrastructure-related retries.

| Check | Before | Stage 2 first attempt |
| --- | ---: | ---: |
| Exposed overall | 204/350 | 204/350 |
| Former validation subset | 76/141 | 76/141 |
| Intent / parameters | 67/70 and 45/70 | 67/70 and 45/70 |
| Documentary / grounding / behaviour component | 23/70, 12/70, 57/70 | 23/70, 12/70, 57/70 |
| Documentary Hit@5, locator component | 56/70 | 57/70 |
| Production Hit@5, all retrieval-labeled cases | 102/140 | 105/140 |
| Supporting source / literal claim support | 155/231 and 19/70 | 156/231 and 19/70 |
| Exact numerical / citation reference checks | 91/91 and 280/280 | 91/91 and 280/280 |

All individual case grades matched the baseline. English passed 38/50, native Hindi 16/50, native Marathi 16/50, Roman Hindi 34/50, Roman Marathi 34/50, mixed Hindi 36/50 and mixed Marathi 30/50. These are exposed component scores and serve as the Stage 3 baseline. Semantic document choice and literal claim grounding remain the principal quality gaps. The fresh independent 350-case confirmation suite remains reserved.

## Protected benchmarks

| Benchmark | Result |
| --- | ---: |
| Phase 2 retrieval and structured checks | 30/30 and 13/13 |
| Phase 3 deterministic | 154/154 |
| Phase 4 multilingual and held-out | 140/140 and 70/70 |
| Phase 4 numerical, citation and consistency | 35/35, 220/220 and 20/20 |
| Previously exposed focused Phase 7 cases | 135/136 |
| Focused numerical, context, clarification, safety and uncertainty | 70/70, 15/15, 10/10 and 24/24 |

The complete backend suite passed 307/307, including archive-enabled tests and the cancellation and disconnect recovery test. The frontend passed 10/10 and the live Chromium smoke passed. The backend suite emitted one existing Starlette test-client deprecation warning.

C092 retains the previously documented supporting-source miss on its frozen expected version. The focused run reopened only the 136 previously evaluated case IDs from the historical fixture. The preserved raw results distinguish the first attempts from the earlier exploratory SQL plans and capacity samples.

## Corpus and runtime verification

The final fingerprint matched the opening fingerprint. The archive retained 246 structured facts, six reviewed documentary facts, 19,355 chunks, 19,355 vectors and the same 384-dimensional multilingual E5 configuration. Separate hashes matched for 716 document versions, 959 resources, 699 documents and 20,645 evidence links. Alembic stayed at `0005_documentary_facts`. PostgreSQL’s postmaster start time was December 19, 10:54:10 IST, consistent with the reported startup. The closing database snapshot showed zero sessions idle in a transaction. The frontend remained unchanged and the live browser smoke test passed.

## Stage 2 acceptance

| Gate | Evidence |
| --- | --- |
| Confirm and address query and connection causes | Historical and controlled reproduction, ordered SQL comparisons and six final reliability runs |
| Three consecutive reliability runs | Passed 19/19 each, 72/72 retrieval operations |
| No unresolved infrastructure failures on 350 exposed cases | Passed, 470/470 retrieval operations |
| Controlled cancellation and disconnect recovery | Passed, savepoint recovery and one bounded standalone disconnect retry |
| Concurrent application service execution | Passed at one, three and five users, with zero outstanding checkouts |
| Protected benchmarks | Passed at the established scores, including the documented C092 limitation |
| Corpus and provenance integrity | All opening and closing fingerprints match |
| Stage 1 integration preserved | Public status reports deterministic execution. Stage 1’s qualified configuration and code are retained. Stage 2 required no hosted inference |
| GitHub synchronization and matching four-job verification | Verify the exact Stage 2 commit through its GitHub Actions run before closing the stage |

The [machine-readable scorecard](../../benchmarks/phase7-stage2/results.json) contains first-attempt case grades, timing and counts. The [benchmark instructions](../../benchmarks/phase7-stage2/README.md) identify the detailed local checkpoints and explain how to resume. The published workflow runs ingestion, frontend, backend and Compose verification. [GitHub Actions on master](https://github.com/Atharva2007create/MMCOE-Vector/actions?query=branch%3Amaster)

## Stage 3 handover

Use the locked exposed component data and Stage 2 execution traces to distinguish source selection from claim support. Review the 13/70 documentary locator misses, the grounded source gaps and the 51/70 literal-support misses along their respective paths. Keep the existing baseline route for protected regression comparisons. Reserve the fresh confirmation suite for its planned gate. Stage 3 remains awaiting explicit authorization.

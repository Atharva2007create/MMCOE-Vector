# Phase 7 Stage 4 | Named archive lookup and paired verification

**Private only. Stage 4 remains open.** The starting checkout was clean on master at b6c8cad, also the remote head. The earlier private candidate is called section. The final candidate is called scoped. The deterministic public route, official records, fixtures, evaluator, models and Stage 3 selector were left unchanged. No hosted calls or costs.

## Frozen results

These four exposed components share the original scenario file, SHA-256 check and strict evaluator. They are development evidence. The separate 70-document component was outside scope. No acceptance threshold was changed. Every aggregate below refers to the same cases.

| Strict component | Opening | Scoped | Gains | Losses |
|---|---:|---:|---:|---:|
| Evidence grounding | 16/70 | 22/70 | 6 | 0 |
| Parameters | 65/70 | 65/70 | 0 | 0 |
| Behaviour | 70/70 | 70/70 | 0 | 0 |
| Intent | 67/70 | 67/70 | 0 | 0 |
| Total | 218/280 | 224/280 | 6 | 0 |

| Subcheck | Opening | Scoped |
|---|---:|---:|
| Grounding required source | 32/70 | 37/70 |
| Grounding literal on that source | 16/70 | 22/70 |
| Grounding expected response status | 46/70 | 37/70 |
| Grounding form, language, citation references and authority boundary, each | 70/70 | 70/70 |
| Parameters in returned context | 65/70 | 65/70 |
| Parameter panel status, intent, form, language, number, source, citation and boundary, each | 70/70 | 70/70 |
| Behaviour status, form, language, reference and boundary, each | 70/70 | 70/70 |
| Behaviour intent, number, source and parameters, each | 21/21 | 21/21 |
| Behaviour no-evidence handling | 49/49 | 49/49 |
| Exact numbers, both panels | 91/91 | 91/91 |
| Citation references and official boundaries, each, including abstentions | 210/210 | 210/210 |
| Answered or partially answered without required grounding source | 14 | 0 |

The status regression matters. Previously the candidate answered 46 questions, including 14 without the required support. Now 37 responses carry the required source, 23 request clarification, eight abstain and two are out of scope. The strict evaluator counts each missing answer as a failure. Correct source identity alone cannot establish a supported claim.

- Full gains and literal gains were 18, 21, 26, 30, 32 and 57. No previously passing question was lost.
- Source gains were 03, 12, 21, 26, 30, 36, 43 and 57. Losses were 22, 31 and 54, now ambiguous.
- Status gains were 12, 21, 30, 36, 43 and 57. Losses were 05, 20, 22, 28, 31, 33, 34, 38, 44, 47, 49, 52, 54, 58 and 59.

## Evidence path and limits

[Case audit](../../benchmarks/phase7-stage4/scoped-audit.csv) pairs each question fingerprint with its slots, retained state keys, observed intent, opening evidence, selected version, review status, clause and citation fingerprints, final checks and human-review flag. [Trace](../../benchmarks/phase7-stage4/scoped.jsonl) records competing metadata matches and filtered passages separately. [Paired summary](../../benchmarks/phase7-stage4/scoped-audit.json) preserves the iterations. A missing result in an older trace cannot distinguish pre-retrieval screening from discovery failure. No source bodies, credentials or student values were exported.

The private locator recognises explicit navigation requests and defers personal guidance, factual lookups, dedicated descriptions and official contacts to the existing service. A bounded, session-local directory holds active archive metadata, with a 4,096-entry fail-closed limit. Matched headings and titles are evaluated for source, department, programme, route and year. Ties request clarification. The database rechecks the selected edition, URL, source, title, year, active state and verification status before reading at most 16 rows. This avoids repeated hybrid searches for named resources. The directory is a snapshot for this offline evaluation, with no live refresh mechanism.

Disclosure checks exclude restricted records and embedded instructions. A block containing contact details may contribute only a safe verbatim section heading. The locator keeps up to three distinct excerpts within 2,100 characters, preserving opening context, table evidence and competing strongly matching lines from the same version. Each excerpt retains its own originating evidence reference. Unverified archive navigation is explicitly limited to locating documents. It cannot certify current admissions conditions.

**Version status for all 70 grounding cases:** 06 and 12 are PARTIALLY_VERIFIED. Every other expected reference is UNVERIFIED. No expected version is fully verified. This is a count of references, not necessarily distinct resources. The audit gives the status of each selected and expected version. Baseline fallback 06 supplied one partial-verification source. Of 36 new archive responses, 35 refer to unverified parents and one refers to a partially verified parent.

### All 56 remaining strict misses

| Cause | Count | Case IDs within the panel |
|---|---:|---|
| Grounding, competing archive versions or departments | 23 | 01, 02, 05, 11, 13, 14, 17, 22, 23, 25, 27, 28, 31, 33, 34, 35, 41, 45, 47, 48, 50, 54, 55 |
| Grounding, source cited and literal present in retrieved row but missing in final excerpt | 10 | 04, 07, 08, 24, 39, 42, 53, 56, 67, 69 |
| Grounding, correct source but literal absent from bounded read | 5 | 03, 12, 36, 43, 65 |
| Grounding, no disclosable excerpt returned | 6 | 38, 44, 49, 52, 58, 59 |
| Grounding, year or programme scope | 2 | 20, 37 |
| Grounding, out of scope | 2 | 40, 68 |
| Parameters, seat removed from conversation memory | 5 | 21, 28, 35, 42, 49 |
| Intent, unchanged misclassification | 3 | 42, 46, 47 |

Two pairs of byte-identical prompts, 33/47 and 38/59, require different versions. Selecting a single prescribed edition from the prompt alone is underdetermined. No tie was broken using labels. None of the 15 outstanding literal targets appears verbatim in its question after folding. Some locator labels use a fragment from the body of an archived resource. A generic page request does not determine which incidental sentence to quote. All 15 are flagged for independent semantic comparison alongside their failed literal score. No semantic equivalence was confirmed or credited. The ten excerpt omissions are still selection deficiencies. No broader quoting or disclosure bypass was used to recover them.

For every seat miss the separate direct planner check matched all expected fields. First-person language triggered sensitive-field suppression. The strict scorer examines the resulting retained state. The five failures remain because retaining the seat would conflict with the privacy constraint. No sensitive value was written to the audit.

## Inclusive latency on the same workload

| P95 ms | Opening | Scoped | Five users A | Five users B |
|---|---:|---:|---:|---:|
| Retrieval, 210 answer cases | 4078.69 | 82.76 | 398.02 | 416.97 |
| Answer service, 210 cases | 4124.01 | 90.10 | 426.94 | 446.38 |
| Grounding retrieval, 70 cases | 7128.85 | 125.32 | 664.50 | 1539.44 |
| Grounding service, 70 cases | 7163.95 | 137.98 | 697.49 | 1664.21 |

Each run includes 70 planner-only probes separately. Search sums all knowledge calls, including setup, plus directory creation, matching, scoped reads and selection. Service timing covers the target turn including answer rendering, excluding test harness scoring, setup and network transport. Five independent service instances split the 280 cases across five concurrent workers in each pass. These are local service benchmarks, not an HTTP load test. The earlier run had overlapping workloads. Resource contention and the increased number of clarifications affect comparisons.

- Sequential metadata initialization took 120.13 ms. The 42 scoped reads took a median 39.56 ms. The single fallback 06 still took 2314.63 ms retrieval and 2333.92 ms service. The goal is P95, not a per-turn guarantee.
- Both five-user runs recorded 91 structured calls, five directory initializations, 42 section reads and two hybrid calls each. Both had zero service errors, logged retrieval failures, result drift or checked-out connections at completion. Directory-only P95 rose to 2812.78 ms in run B across five cold starts. The PostgreSQL statement timeout stayed at two seconds.
- The timing improvement applies to this named-resource workload. It does not resolve Stage 3 latency.

## Iterations, protected checks and reproduction

The first directory experiment scored 16/70, then the context-preserving revision 20/70, then bounded selection 21/70. Retaining equally relevant clauses restored the last lost control and reached 22/70. The first 140-case partial run hit a logging type error and was excluded. The first complete protected pass on the 22/70 variant recovered both innovation council sources but intercepted a department introduction and four translated contact responses. The final scoped build prioritises the existing specialised routes. The prior ledgers are preserved. Only scoped is the final candidate.

### Protected and system verification

| Check | Opening | Final |
|---|---:|---:|
| Phase 2 retrieval / exact | 30/30 and 13/13 | 30/30 and 13/13 |
| Phase 3 including both council sources | 152/154 | 154/154 |
| Phase 4 overall / held out | 140/140 and 70/70 | 140/140 and 70/70 |
| Each of seven language forms | 10/10 | 10/10 |
| Detection, form, response language, localisation and intent, each | 140/140 | 140/140 |
| Year / number / citations | 77/77, 35/35, 220/220 | 77/77, 35/35, 220/220 |
| Consistency / safety / taxonomy | 20/20, 21/21, 47/47 | 20/20, 21/21, 47/47 |
| Focused fee and context turns | 18/18 | 18/18 |
| Focused retrieval / service P95 ms | 19.07 / 23.38 | 19.07 / 23.56 |

No protected case mismatches in the [final run](../../benchmarks/phase7-stage4/scoped-protected.json). Core fingerprints matched, covering 246 structured facts, 19,355 chunks and 19,355 embeddings, with six verified documentary facts separately counted. No supplementary index rebuild or independent rehash.

The local checks passed 28 synthetic candidate controls, 110 relevant backend tests (30 deselected, one Starlette deprecation warning) and 10 frontend tests. Browser smoke confirmed the welcome page, live chat availability and health on the unchanged public route. This was not a browser deployment of the private candidate. Ruff checks passed.

### Reproduction

Use a fresh output location for the generated ledgers. The runners refuse overwrite. The same local governed fixture and PostgreSQL archive are required. From the repository root with backend and benchmarks/phase7-stage4 on PYTHONPATH and the existing local environment:

    python benchmarks/phase7-stage4/replay.py scoped
    python benchmarks/phase7-stage4/concurrency.py scoped
    python benchmarks/phase7-stage4/guard.py scoped
    python benchmarks/phase7-stage4/audit.py
    python -m pytest -q benchmarks/phase7-stage4/test_candidate.py benchmarks/phase7-stage4/test_locator.py

The audit also reads the retained iterations. The earlier locator, revision, bounded and frozen files capture discarded variants. Their scores are historical, not combined with the final scoped output. The application never imports the benchmark candidate.

### Separate Stage 3 carry-forward

Stage 3 remains open. Engineering document Recall@30 is 66/70 against 67. Original and older Hindi document Hit@5 are 8/10 each against 9. Exposed-source retrieval P95 remains 2.401 s and the earlier five-user P95 values remain 2.460 s and 2.408 s against under 2 s. C092 remains 135/136. Newer-source 12/14 packaging and passage Hit@5 are development diagnostics with unverified parents. Independent transfer, verification and human review remain outstanding. No Stage 5 work or deployment.

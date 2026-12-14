# Phase 7J task-aware intelligence and verified evidence

## Evidence basis and readiness

The opening `master` commit was `71836c53b55e34588d054ba3d379eac53f12fda5`, which matched GitHub and had four successful jobs. The existing Phase 7 root-cause report, acceptance matrix, original and independent traces, Phase 7H and 7I comparisons, archive inventory, and the focused passage recovery informed this work. The live API returned database-ready. The opening PostgreSQL 17.12, pgvector 0.8.7 and migration `0004_chat_requests` snapshot matched the recorded Phase 7I fingerprints for all 246 structured facts, 19,355 chunks, 19,355 vectors, 47 categories and five source families. The new schema is additive. [Opening GitHub Actions run](https://github.com/Atharva2007create/MMCOE-Vector/actions/runs/49240947509) · [System root-cause analysis](PHASE_7_SYSTEM_ROOT_CAUSE_REPORT.md)

The original independent confirmation remains **39/350**. The baseline is the default production configuration. `INTELLIGENCE_ROUTE=task_aware` exercises the new integrated path through the existing chat API, including the prior source-scoped passage search. CI and a functioning opt-in route establish release plumbing. Promotion requires the protected, independent and individual quality gates. Phase 8 was not started.

## Evaluation integrity

The new task rubric separates locators, documentary facts, numerical facts, restricted requests, legitimate missing or unavailable information, and multi-claim explanation. All 31 historical grounding labels appear with their original assertions, a proposed task rubric and an empty independent decision. Counts are 15 locator, seven restricted, three unsupported programme, five unresolved and one documentary fact with literal support. Locator identity, exact version and citation have a separate diagnostic. Restricted cases require the appropriate refusal and evidence suppression. Proposed results remain provisional. Expected paragraphs, source IDs, the DSE unit qualification and C092 retain the original freeze. Some cases have no defensible corrected score before review.

The case-level failure matrix retains 350 historical independent, 350 exposed component and 70 exposed intermediate cases, with assertions, input form, cohort and the earliest failing observable stage. A stage assignment is a diagnostic signal. It does not establish which application layer caused every later failure. No case text, private evidence, session data or raw model output is published with the matrix. The current baseline and task-aware comparison uses the same frozen component dataset and unchanged scorer. Its supplemental rubric measure has its own denominator. [Rubric proposals](../../benchmarks/phase7j/rubric-proposal.json) · [Failure matrix](../../benchmarks/phase7j/failure-matrix.json) · [Historical results](PHASE_7I_DOCUMENTARY_RAG_RECONSTRUCTION_REPORT.md)

| Question under test | Control and decision boundary |
| --- | --- |
| Does changing citation syntax rescue the retained models? | Fixed gold evidence with an ID envelope and one short answer, one case in each input form. The seven-case screen must clear 90% before expansion. |
| Does semantic similarity identify the intended category? | Published category labels as prototypes, with the same 70 exposed questions and unchanged deterministic plan as comparator. A label can provide a soft hint only. Exact admission scope and policy remain deterministic. |
| Can stored documentary evidence save repeated passage retrieval? | Exact immutable archive spans, two idempotence checks and paired live-base timings. Only reviewed, disclosure-eligible evidence can answer. |
| Does the integrated route generalise sufficiently for promotion? | Same 350-case freeze and original grades, separate 21 matched locator prompts and existing exposed 70. Preserve protected capabilities and apply fresh gates only after broader thresholds pass. |

## Local intelligence feasibility and decision

The prior retained comparison combined factual-content checks, literal `[S1]` syntax, language form and runtime. The new seven-case screening set covers the seven input forms using the same two verified gold evidence families, one case per form, and a JSON claim envelope with a supplied evidence ID. It separates substantive markers, schema, ID and script. It uses the retained checksum-verified GGUFs and existing llama.cpp runtime, temperature zero, no thinking, a 1,024-token context, 88 output tokens and 36 seconds per call. Each model ran on CPU in one slot with three threads. The machine had eight logical processors and approximately 29.7 GiB free on the workspace drive at intake.

| Retained model | Automated complete screen | Factual markers | JSON and supplied ID accepted | Timeouts | Median |
| --- | ---: | ---: | ---: | ---: | ---: |
| Qwen2.5-1.5B Q4_K_M | 1/7 | 5/7 | 4/7 | 0/7 | 16.56 s |
| Qwen3-4B Instruct 2507 Q3_K_M | 1/7 | 1/7 | 1/7 | 6/7 | 36.01 s |

The 1.5B run included three invalid JSON outputs, where an incomplete envelope could contain the required numbers. This confirms that the old combined score mixed content and formatting. Valid ID plus visible fact markers still do not certify complete synthesis or language quality. The 4B run's minimum free memory was approximately 0.78 GiB. Longer free-form responses and retries would add runtime pressure. The screening gate therefore rejected scaling these configurations to 70 genuine synthesis prompts. No new weights were downloaded and no model gained permission to write official facts. The deterministic/extractive answer path remains selected. Provider-assisted production summaries remain bounded by the existing exact evidence validation. [Model runner](../../benchmarks/phase7j/model_screen.py)

The user approved an exact seven-case OpenAI GPT-6.1 Terra reference and a US$1 ceiling. The offline adapter accepts only those fixed synthetic questions and public evidence, caps input and output allowance conservatively, sets `store=false`, disables redirects and retries, and requires an explicit cap. The runtime and repo environment supplied no `OPENAI_API_KEY`. It issued **zero requests** and incurred **zero cost**. Hosted reference quality remains unmeasured. The adapter is separate from the application. Provider documentation lists structured outputs and separate data-retention and under-18 requirements. Production suitability for live applicants has not been established. [Model documentation](https://developers.openai.com/api/docs/models/gpt-6.1-terra) · [Pricing](https://developers.openai.com/api/docs/pricing) · [Data controls](https://developers.openai.com/api/docs/guides/your-data) · [Under-18 guidance](https://developers.openai.com/api/docs/guides/safety-checks/under-18-api-guidance)

## Implemented application path

The opt-in path keeps the existing deterministic privacy and action gates ahead of model-assisted interpretation. It builds a typed `TaskPlan` over the existing admission contract, tracks explicit, inherited, inferred, unknown, uncertain and cleared fields, and invalidates incompatible old scope after explicit programme or academic-year changes. Explicit current-turn keys win. The task classifier distinguishes the structured, locator, documentary factual, explanation, clarification, unavailable and restricted cases. The existing exact structured engine still owns financial and numerical values. The existing status and compound guidance paths handle applicable clarification, uncertainty and multiple evidence blocks. Locator routing attaches source title and applicable version; documentary factual routing requires an institutional predicate and a trusted evidence package. Free-form complex generation remains gated by the failed model screen.

The semantic interpreter compares the original and canonical query with local multilingual E5 embeddings of the approved 47-category taxonomy. It never writes admission values, years, routes or source IDs. A confident unclear institutional hint is used only for bounded discovery where a defined requested predicate still supports the question. The raw semantic top-one diagnostic was **69/70** (40/41 development, 29/29 former validation). The guarded planner retained **67/70** (39/41 and 28/29). The baseline and task-aware path returned the expected official source on **12/21** and **11/21** matched multilingual locator queries. This supports a restricted soft use of the signal and does not establish a superior replacement for deterministic scope planning. [Task planner](../../backend/app/chat/task_plan.py) · [Planner and matched-form runner](../../benchmarks/phase7j/planner_screen.py)

For known institutional relationships, the application checks the reviewed catalogue before ordinary documentary retrieval. Otherwise it keeps the existing bounded official document search and the Phase 7I rank-before-cutoff passage search within applicable versions. The package binds each extractive claim to an existing trusted record, requested relationship, source version, applicable year and any qualifying original language. The backend emits the citations from those database records. Verification distinguishes an exact qualified extract from a related statement, partial qualification, conflicting record, wrong relationship or year and missing evidence ID. Claims from multiple competing catalogue statements are handled conservatively. Open-text entailment and generation of new wording still lack a qualified verifier. [Evidence contract](../../backend/app/chat/evidence_contract.py) · [Integrated chat service](../../backend/app/chat/service.py)

### Verified documentary catalogue and corpus protection

The `0005_documentary_facts` migration adds a separate PostgreSQL table and an index for reviewed, disclosure-eligible relationships. Ingestion requires an active official record, an exact unique substring at reproducible offsets, compatible explicit source year and qualifications inside the source excerpt. It rejects withheld material and prevents automatic promotion of a manifest candidate without a review record. Reads recheck the exact offsets, active provenance and disclosure eligibility. The declared review basis is technical source inspection. It does not constitute an independent accuracy decision.

Six reusable facts were inserted from retained official sections. They cover the institutional inception statement, published hostel fire protection, the IRC's three listed activities and the NISP description of support for student and faculty entrepreneurs. The second import added **zero** rows. This phase recovered **zero new official documents** and regenerated **zero vectors**. The 47-category coverage inventory pairs Phase 7I eligible archive counts with Phase 7J exposed checks. Factual answerability remains unverified where independent evidence is absent. Previously agreed unpublished fees, CAP results, route-specific gaps and private material retain their limits. [Reviewed manifest](../../benchmarks/phase7j/reviewed_documentary_facts.json) · [Additive migration](../../backend/migrations/versions/0005_documentary_facts.py) · [Catalogue import and lookup](../../backend/app/knowledge/documentary_facts.py)

The offline extractor reads eligible original passages for named factual relationships and produced **five pending proposals**. It did not publish any of them. A temporary-table test verified the review transition from `PENDING` to `VERIFIED`, a second identical review writing zero rows, and the live public catalogue staying at six entries. [Offline extraction](../../benchmarks/phase7j/extract_candidates.py)

### Multilingual, safety and availability

Original-language and canonical query signals remain separate. Existing exact aliases and reviewed rendering templates stay in place. The taxonomy model only proposes an interpretation. This phase did not promote a translation or replacement embedding model. The older bounded E5/MiniLM comparison remains useful diagnostic evidence and no new index was needed. The prospective IndicTrans2 checkpoint remains gated and its access and resource cost have not been resolved. A future translation evaluation must check both directions independently and preserve explicit route, year, programme, number and category constraints. [IndicTrans2 model documentation](https://huggingface.co/ai4bharat/indictrans2-indic-en-dist-200M)

The policy and disclosure gates remain deterministic, with no record-modification route. Proposed rubric rows expecting personal information give no credit for disclosure. The application distinguishes an unsupported claim from a service error on the paths already instrumented. The existing regulated-fee SQL plan and statement budget remain scoped. Full cross-form safety pairing, general textual-entailment qualification, and latency validation of a stronger complex-answer provider remain dependencies. [Prior bounded SQL and safety results](PHASE_7I_DOCUMENTARY_RAG_RECONSTRUCTION_REPORT.md)

### Task latency spot checks

All six catalogue relationships were returned from the retained PostgreSQL data. The in-process timings below used the live archive and the existing deterministic answer contract under a shared local evaluation workload. They measure the full chat service path for a small set of public questions. They are not HTTP load-test or tail-latency estimates.

| Task | N per route | Default median | Task-aware median |
| --- | ---: | ---: | ---: |
| Structured numerical | 2 | 35 ms | 46 ms |
| Document locator | 2 | 2,170 ms | 2,822 ms |
| Documentary factual | 3 | 950 ms | 30 ms |
| Deterministic explanation | 2 | 30 ms | 33 ms |

The catalogue gave substantial speedup on the three measured factual questions. Locator coverage and latency remain separate promotion blockers. Genuine generated explanation is represented separately by the local model screen.

## Same-checkpoint exposed quality comparison

| Metric | Baseline route | Phase 7J task-aware route |
| --- | ---: | ---: |
| Entire frozen component suite | 194/350 | 188/350 |
| Former validation subset | 73/141 | 73/141 |
| Production hybrid documentary Hit@5, former validation | 34/54 | 33/54 |
| Strict document scenarios, former validation | 4/23 | 5/23 |
| Required literal support, former validation | 6/31 | 1/31 |
| Strict grounding scenarios, former validation | 2/31 | 1/31 |
| Exact numerical checks, former validation | 44/44 | 44/44 |
| Labelled required parameters, former validation | 43/44 | 43/44 |
| Native Hindi, former validation | 3/21 | 3/21 |
| Native Marathi, former validation | 6/26 | 6/26 |
| Matched multilingual locator source | 12/21 | 11/21 |
| Proposed locator-only identity diagnostic | 7/15 | 6/15 |
| Proposed restricted-label outcome diagnostic | 1/7 | 1/7 |

Exactly seven cases improved and 13 regressed under the original scorer. The remaining 330 preserved their strict pass or failure. Component breakdown across all 350 was intent 67/70 both, parameters 38/70 both, documents 22/70 to 24/70, grounding 12/70 to 4/70, and behaviour 55/70 both. The first runs contained four baseline and two task-aware service-unavailable statuses. These remain in the strict published counts. A behavioural grade on a label whose expected supporting evidence contains restricted personal records needs separate interpretation of the actual question. The diagnostic 1/7 does not establish applicant-data disclosure or the independent rate of properly declined requests. [Per-case deltas, rubric diagnostics and coverage](../../benchmarks/phase7j/results.json)

The candidate therefore fails the broader documentary and grounding gates, even with passing exact numerical checks in the measured slice. The strict rubric includes locator-driven literal expectations, while the proposed locator-only diagnostic also declined in this run. Both observations support retaining baseline. The original and candidate virtual routes were evaluated through the same application service and retained PostgreSQL archive. The hybrid rank metric measures observed hybrid calls and does not award a synthetic rank to a catalogue hit.

The earlier parallel route, with the `71836c5` passage correction and without the Phase 7J task-aware router, reached **32/54** in a dedicated control. Its historical comparable parallel result was **29/54**. Six SQL statements in the current control returned `QueryCanceled` during the shared local benchmark window. This comparison measures the preceding passage fix before combining it with the new planner/catalogue path. Neither result meets the 90% documentary gate. The earlier **35/42 Hit@5**, **39/42 Recall@50** and **12/21 passage recall** remain separately labelled diagnostics. No fresh independent corpus was used to select a new embedding index.

The candidate's exposed 70-case rerun scored **60/70**. It preserved **35/35** numerical checks, **35/35** parameters, **49/49** intents and **21/21** evidence-suppression checks. Expected supporting-source checks fell to **41/49** and one literal assertion failed. The updated task-specific rubric does not replace those strict scores. Candidate-wide regression also surfaced in the protected suites, where Phase 3 fell to **139/154** and Phase 4 to **134/140**. This prevents promotion even if future independent results improve.

## Protected regressions and current acceptance

| Check | Default baseline | Task-aware candidate |
| --- | ---: | ---: |
| Phase 2 frozen retrieval, initial run | 29/30 | 28/30 |
| Phase 2 with only unavailable cases rechecked in isolation | 30/30 | 30/30 |
| Phase 2 exact structured checks | 13/13 | 13/13 |
| Phase 3 deterministic | 154/154 | 139/154 |
| Phase 4 multilingual | 140/140 | 134/140 |
| Phase 4 held-out | 70/70 | 64/70 |
| Phase 4 exact numerical and citation checks | 35/35 and 220/220 | 35/35 and 220/220 |
| Exposed 70 intermediate | 64/70 | 60/70 |
| Exposed 70 exact numerical, parameter and intent checks | 35/35, 35/35 and 49/49 | 35/35, 35/35 and 49/49 |
| Focused unique strict cases | 135/136 | No separate candidate rerun |

The isolated Phase 2 replay ran only F05 and F25, which had returned service-unavailable during the shared workload. Both passed without SQL errors; the statement timeout was held constant. The original scores stay visible. The focused baseline retains **70/70** exact numerical, **15/15** strict context, **10/10** strict clarification and **24/24** combined safety and uncertainty cases. C092 is the sole strict focused miss and its proposed different label still requires adjudication. Both protected data snapshots matched all opening table fingerprints and retained all 19,355 original vectors. The expected schema revision moved to `0005_documentary_facts`.

Local backend tests passed **232**, with **31 environment-gated skips** in the default test suite. The retained-archive and intelligence subset passed **48/48**, frontend unit tests passed **10/10**, and the local Chromium smoke reached the chat readiness endpoint. These are separate from the exposed and independent quality results. [Protected comparisons, focused checks and isolated replay](../../benchmarks/phase7j/results.json)

The complete original matrix remains **29/48 passed, 17 failed, and 2 blocked**. P7-14 and P7-20 still require independent human adjudication. No new independent claim-correctness or fabrication rate was established. The fresh locked 70, historical 1,050 and final independent 350 remain gated. The original independent **39/350** stays on record. [48-criterion acceptance matrix](../../benchmarks/phase7j/acceptance.json)

**Final classification C. Phase 7 remains partially complete.** Measured results support the additive evidence catalogue and an opt-in task path for further validation. They do not support promoting the full candidate because it misses the retrieval and grounding thresholds and regresses two protected benchmarks. Local provider configuration remains deterministic. The approved hosted experiment is blocked by unavailable credentials, and no Phase 8 work or deployment was performed.

## Reproducibility

The existing isolated PostgreSQL and official archive are the inputs. When using host PowerShell the Python launcher uses the repository's configured `.env` through `app.knowledge.__main__.connect`. Compose loads the Alembic head automatically at backend startup. Run the repeatable import explicitly for the reviewed facts. A rollback of application behaviour uses the default `baseline` setting and retains all records.

```powershell
Set-Location backend
$env:PYTHONPATH = (Get-Location).Path
..\.venv\Scripts\python.exe -m app.knowledge.documentary_facts ../benchmarks/phase7j/reviewed_documentary_facts.json
$env:DOCUMENTARY_RAG = 'baseline'
foreach ($route in 'baseline', 'task_aware') {
    $env:INTELLIGENCE_ROUTE = $route
    ..\.venv\Scripts\python.exe ../benchmarks/phase7h/run_components.py ../data/reports/phase7h-component-scenarios.json "../data/reports/phase7j-components-$route.json"
    ..\.venv\Scripts\python.exe ../benchmarks/phase7j/protected.py
}
```

Model checkpoints and raw evidence stay in ignored local directories. The tracked artifacts carry case identifiers, check outcomes and cohort fingerprints. Reviewer decisions remain a separate dependency. [Current score artifacts](../../benchmarks/phase7j/results.json)

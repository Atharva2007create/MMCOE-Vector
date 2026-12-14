# Gemini 4 Carbon migration

> Historical checkpoint. The current private runner is documented in the [Hydrogen evaluation report](GEMINI_4_HYDROGEN_EVALUATION_REPORT.md).

## Outcome

The migration opened on clean local and remote `master` at `0ca92320c732f40101105c3702978a889c600cda`. The opening CI run passed Ingestion, Backend, Frontend and Compose. The prior Phase 7 acceptance remains 29/48 passed, 17 failed and two blocked. The baseline remains the selected route. [Opening CI](https://github.com/Atharva2007create/MMCOE-Vector/actions/runs/49291772064) · [Phase 7J report](PHASE_7J_TASK_AWARE_INTELLIGENCE_AND_VERIFIED_EVIDENCE_REPORT.md)

The web app uses deterministic evidence assembly and rendering. It has no Qwen or llama.cpp startup, health or fallback dependency. The two hosted adapters implement evidence selection and exact extractive summaries for isolated evaluations. Google Cloud's standard Generative AI terms restrict use in an online service likely to be accessed by people under 18. The MMCOE applicant audience includes minors, so web startup never constructs a Carbon provider, even if `LLM_PROVIDER=gemini`. A verified enterprise project alone would leave that use restriction in force. [Google Cloud service terms, AI/ML §20(d) and §34](https://cloud.google.com/terms/service-terms)

The operator chose to skip paid inference. Zero Gemini inference calls were sent and US$0 was incurred. Account-level entitlement, API enablement, billing and ADC were unverified. No new cloud service or billing resource was created. The SDK transport is tested offline. Live generation, multilingual quality, model identity returned by Google, and production use remain unverified.

## Provider and historical inventory

| Path | Previous responsibility and disposition |
| --- | --- |
| `backend/app/main.py`, `backend/app/core/settings.py`, `backend/app/chat/generation.py`, `backend/app/api/chat.py`, `.env.example` | The opt-in localhost llama.cpp extractive path could use Qwen 1.5B. The alternative localhost Ollama provider accepted compatible local models and selected evidence IDs. Both are removed from the web app. The dormant Gemini Developer API adapter is superseded by the Cloud transport. |
| `backend/app/chat/service.py` | The existing model slot follows verified evidence and language checks, with privacy, sensitive fields, conflicting evidence and profiles excluded. The service, planner, citation resolution, response validation and conversation logic were preserved. |
| `backend/app/chat/query.py`, `evidence_contract.py`, `render_language.py`, semantic interpretation and retrieval | No production Qwen dependency in query planning, model-assisted semantic interpretation, claim verification or translation. Their existing deterministic or embedding-based paths were preserved. |
| `backend/app/chat/_historical_qwen.py`, `live_evaluate.py`, `multilingual_evaluate.py --live`, `phase7_generation.py` | Explicit historical runners retain Qwen 1.5B for reproducing Phase 3–7 results. They are outside application startup and ordinary CI inference. |
| `benchmarks/phase7-remediation/generation.py`, `phase7h/compare_parsers.py`, `phase7i/gold_generation.py`, `phase7j/model_screen.py` | Historical localhost experiments and Qwen 1.5B/4B controls. Retained weights, checksums, logs and benchmark results were preserved. The Carbon runner shares the exact Phase 7J synthetic prompts, evidence, schema and scorer. |
| `backend/app/knowledge/phase7_integrity.py` | The historical integrity audit can hash the retained Qwen file. It contributes no inference to the application. |
| `compose.yaml`, `compose.knowledge.yaml`, `backend/Dockerfile` | There was no local LLM service in Compose. The existing Python image installs the updated locks. No credentials or model containers were added. |

The extractive request continues to carry the same verified blocks, intents, limitations, answer language and script. The existing request deliberately omits the applicant's raw question and history. Gemini's response schema restricts the shape and permitted evidence IDs. Exact ID-to-text matching, qualification, numerical fidelity and citation provenance continue through the existing validators. The evidence-order adapter preserves the older instruction and ID contract. No additional AI-assisted responsibilities were introduced.

## Private SDK configuration and spending controls

`google-genai==2.34.0` calls `GenerateContent` on Gemini platform via Google Cloud ADC, with exact model `gemini-4-carbon` and an enabled, verified enterprise project in `global`, `us` or `eu`. The implementation accepts ADC as its single authentication mechanism. The SDK timeout defaults to 36 seconds. The application keeps its existing bounded validation attempts and the controlled live runner issues one SDK call per case with automatic retries disabled. The model can use LOW, MEDIUM or HIGH thinking. MEDIUM is the default. The 1,024-token output default includes reasoning, with a maximum configurable output of 4,096. The cap is below the non-streaming continuation threshold. Tools and access to hidden reasoning are disabled. Returned text is accepted only from a single completed candidate and routed through the original validators. [Carbon model card](https://docs.cloud.google.com/gemini/platform/models/gemini/4-carbon) · [Developer guide](https://docs.cloud.google.com/gemini/platform/models/guides/gemini-4-carbon) · [Structured output](https://docs.cloud.google.com/gemini/platform/models/capabilities/control-generated-output) · [SDK](https://pypi.org/project/google-genai/2.34.0/)

Published on-demand rates from 1 December 2026 are US$4/US$20 per million input/output tokens globally, or US$4.40/US$22 per million in supported non-global locations. Output includes thinking. The adapter checks a conservative text-only input estimate including the schema, limits concurrency, and reserves the full configured token ceiling before each attempt. Attempt count and estimated spend are shared across the run. A timed-out or rejected attempt keeps its reservation. The operator runner defaults to zero authorised requests without an explicit cap. It records provider-reported token counts, estimated spend and elapsed time where available. Rates exclude tax and contract-specific charges. The application estimate is separate from actual Cloud Billing. [Google pricing](https://cloud.google.com/model-garden/pricing?trk=public_post_comment-text)

At the default 5,000 input estimate and 1,024 output tokens, a global request reserves US$0.04048. A non-global request reserves US$0.044528. Smoke plus the seven-case screen reserve an estimated US$0.32384 globally or US$0.356224 non-globally. A larger evaluation requires separate approval after counting model-dependent cases. Deterministic and retrieval-only cases incur no model calls. The authorised amount for this run was US$0.

### Local use

For the admissions application use the existing `docker compose up -d --wait` workflow. Standard chat readiness remains independent of any Google service. Remove any historical `LLM_PROVIDER=llama_cpp` or `LLM_PROVIDER=ollama` override from a local shell before starting the updated backend.

For a future expressly approved **private** run, first verify Carbon entitlement in the existing Cloud project, the Gemini platform API, billing arrangements, IAM and the region. Use locally configured ADC. The smoke invokes the same backend evidence and citation validation against a fixed public excerpt. Run the seven-case comparison only after smoke succeeds. The SDK scripts write into ignored `data/reports` and refuse to overwrite a previous run. [Google ADC setup](https://docs.cloud.google.com/gemini/platform/models/start/gcp-auth)

```powershell
Set-Location 'C:\Users\Atharva\Documents\Codex\2026-12-06\ge\MMCOE-Vector'
.venv\Scripts\python.exe -m pip install -r backend\requirements-knowledge.lock
gcloud auth application-default login
$env:GOOGLE_CLOUD_PROJECT = '<verified-project-id>'
gcloud auth application-default set-quota-project $env:GOOGLE_CLOUD_PROJECT
$env:GOOGLE_CLOUD_LOCATION = 'global'
$env:PYTHONPATH = 'backend'
# Example caps for the default settings, subject to explicit operator approval.
.venv\Scripts\python.exe benchmarks\phase7j\carbon_screen.py data\reports\carbon-smoke.json --smoke-only --approved-cents 5
.venv\Scripts\python.exe benchmarks\phase7j\carbon_screen.py data\reports\carbon-seven.json --approved-cents 35
```

## Scores and integrity

| Metric | Qwen 1.5B | Qwen 4B | Gemini 4 Carbon |
| --- | ---: | ---: | --- |
| Complete automated synthesis screen | 1/7 | 1/7 | Unmeasured |
| Required factual markers | 5/7 | 1/7 | Unmeasured |
| Valid JSON and supplied evidence ID | 4/7 | 1/7 | Unmeasured |
| Timeouts | 0/7 | 6/7 | Unmeasured |
| Median latency | 16.56 s | 36.01 s | Unmeasured |
| Actual hosted calls and cost | 0 / US$0 | 0 / US$0 | 0 / US$0 |

| Migration scorecard | Previous | After migration |
| --- | --- | --- |
| Admissions model route | Deterministic default, optional Qwen 1.5B/Ollama on local routes | Deterministic. Carbon adapters available for isolated evaluation |
| Qwen 4B and local inference | Historical 4B experiment, llama.cpp for optional Qwen path | Historical artifacts retained. No application process is required |
| E5, MiniLM, PostgreSQL and pgvector | 384-dimensional E5 and existing experimental indexes, PostgreSQL 17.12 and pgvector 0.8.7 | Preserved |
| Model authentication, access, real messages | Carbon unconfigured | ADC/SKU/project/region configuration implemented. No live authentication, access or generation verified |
| Retrieval, numerical engine, planner, frontend | Approved baseline | Code unchanged |
| Original corpus and reviewed documentary facts | 246 facts, 19,355 chunks and 19,355 vectors, six reviewed documentary facts | Opening and closing counts and fingerprints match |
| Backend suite | 232 passed, 31 skipped | 243 passed, 31 environment-gated skips. Separate archive-enabled suite 39/39 |
| Frontend | 10/10 | 10/10. Existing Chromium readiness smoke passed |
| GitHub Actions | 4/4 at opening commit | Pending push and verification of this commit. [Master Actions](https://github.com/Atharva2007create/MMCOE-Vector/actions?query=branch%3Amaster) |

All seven historical request bodies and their scores for fixed mock responses matched the original runner byte-for-byte and field-for-field, excluding elapsed time. Pip check, Ruff lint and formatting, and Compose configuration validation passed. The Docker Desktop named pipe denied direct container inspection in this session. The existing live stack was reachable through HTTP and PostgreSQL.

The existing E5 model produced 384 dimensions. Opening schema revision was `0005_documentary_facts`. The original facts, chunks, vectors, sources, categories, domains, and reviewed documentary facts were hashed using read-only queries against the retained database. The complete opening and closing snapshot SHA-256 was identical, `65dc03a00655488563ae303a5e2ed09ec0775334ea6913bf2ad3a63388a9b7c7`. No documents, facts, chunks, embedding vectors or indexes were written during this migration. There was no running local llama-server process at intake, so a before-and-after CPU or RAM comparison is unavailable.

| Protected baseline | Migration run |
| --- | --- |
| Phase 2 retrieval, 30/30 | 29/30 original run with F05 reporting service unavailable. Isolated F05 replay passed. Both results are retained |
| Phase 2 structured checks, 13/13 | 13/13 |
| Phase 3 deterministic, 154/154 | 154/154 |
| Phase 4 multilingual, 140/140 | 140/140 |
| Phase 4 held-out, 70/70 | 70/70 |
| Phase 4 numerical, 35/35 | 35/35 |
| Phase 4 citations, 220/220 | 220/220 |
| Focused strict baseline, 135/136 | 135/136. C092 is the same supporting-source assertion miss |
| Focused exact values, 70/70 | 70/70 |
| Focused context, 15/15 | 15/15 |
| Focused clarification, 10/10 | 10/10 |
| Focused safety and uncertainty, 24/24 | 24/24 |

## Changed-file audit

| File | Purpose and behavioural change |
| --- | --- |
| `.env.example` | Configuration. Removed retired local/provider settings and documented private project, region and exact model placeholders. |
| `.github/workflows/ci.yml` | Testing. Added the offline SDK wire tests to Backend without introducing credentials or paid calls. |
| `backend/app/api/chat.py` | Availability. Reports deterministic or provider-ineligible generation. Existing database availability logic remains. |
| `backend/app/main.py` | Provider wiring. Removed automatic local-provider construction and retains the admissions eligibility boundary. |
| `backend/app/core/settings.py` | Configuration. Removes obsolete provider choices and inactive AI Developer API placeholders. |
| `backend/app/chat/generation.py` | Provider compatibility. Extractive capability marker replaces the llama.cpp class check. Evidence payload, ranking, size checks, factual validation and fallback remain. |
| `backend/app/chat/gemini.py` | Integration. ADC, exact SKU, both existing response contracts, response metadata, bounded transport and cost controls for private tests. |
| `backend/app/chat/_historical_qwen.py` | Historical compatibility. Retains the old localhost adapter outside the application entry point. |
| `backend/app/chat/live_evaluate.py` | Historical compatibility. Uses the archival adapter, preserving the old grading and controls. |
| `backend/app/chat/multilingual_evaluate.py` | Historical compatibility. Drops the retired runtime selector from the explicit old live suite. |
| `backend/app/chat/phase7_generation.py` | Historical compatibility. Keeps the explicit old live suite available through the archival adapter. |
| `backend/requirements.lock` | Dependency lock. Pins the SDK and dependencies with the existing backend versions. |
| `backend/requirements-ingestion.lock` | Dependency lock. Charset normalizer retains its pinned version and now comes from the shared lock. |
| `backend/tests/test_chat.py` | Testing. Existing exact claim validation also covers the Carbon extractive provider. |
| `backend/tests/test_gemini.py` | Testing. Offline SDK serialization, response and usage handling, provider errors, budget and web eligibility. |
| `benchmarks/phase7-remediation/generation.py` | Historical compatibility. The explicit old generation replay no longer sets the retired runtime selector. |
| `benchmarks/phase7j/model_screen.py` | Testing. Shares the original seven-case request and scorer without changing grades or prior output. |
| `benchmarks/phase7j/carbon_screen.py` | Testing. Provides paid opt-in public-evidence smoke and frozen comparison commands, with explicit caps. |
| `docs/phases/GEMINI_4_CARBON_MODEL_MIGRATION_REPORT.md` | Documentation. Configuration, integrity, scores and decision. |

No Phase 8 work or deployment was performed.

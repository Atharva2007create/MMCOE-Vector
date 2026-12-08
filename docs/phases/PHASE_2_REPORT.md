# Phase 2 — Knowledge base and retrieval

Phase 2 adds local processing of the approved institutional corpus, a PostgreSQL knowledge base and internal evidence retrieval. The handover is for future chatbot integration after Phase 2 verification.

## Starting point and corpus audit

Local and remote `master` matched `2e9020d9a1902904d75a22b053a796174065d051`. All four Phase 1 closure jobs passed. The local intake audit reconciled 1,042 inventoried URLs, 701 collected URLs, 187 restricted URLs and 154 failed URLs. The 734 validated manifest references point to 733 original content hashes and 687 distinct retained raw or sanitized objects. Retained versions consist of 488 HTML, 237 PDF and 9 XML references. Phase 1 isolated 12 raw and 12 extracted copies under local quarantine. [Phase 1 closure run](https://github.com/Atharva2007create/MMCOE-Vector/actions/runs/48043921838) · [Phase 1 handover](PHASE_1_REPORT.md)

The post-screening preparation checkpoint has 716 versions, including 33 historical versions and four hash-checked manual review supplements. It represents 699 document identities, 715 artifact hashes, 468 documents with chunks, 19,345 chunks and 20,635 evidence references. The preparation excluded 83 resource URLs on privacy grounds, held back another three versions and one individual chunk during content screening, and excluded two CET versions outside the project scope. These counts describe the local prepared snapshot. The database load and evaluation have their own counts below.

The snapshot keeps all 15 domains and 47 categories. Classification rules assigned 45 categories to document chunks. The gap and discrepancy register has 53 entries. Category labels describe candidate evidence. Coverage and verification are assessed independently.

## Processing and schema

```mermaid
flowchart LR
    A[Phase 1 manifests and verified reviews] --> B[Provenance and privacy screening]
    B --> C[Versions and official evidence references]
    B --> D[Structured extracts and validation]
    C --> E[Page and heading chunks]
    E --> F[Local multilingual E5]
    C --> G[(PostgreSQL and pgvector)]
    D --> G
    F --> G
    G --> H[Structured lookup, keyword and cosine search]
    H --> I[Rank fusion and cited evidence]
```

| Tables | Role |
| --- | --- |
| `kb_source`, `kb_resource` | Five source families and permitted official URLs with collection disposition. |
| `kb_document`, `kb_version` | Content identities, year and exam context, resource-specific original and extracted hashes, previous-version reference and active marker. |
| `kb_chunk`, `kb_evidence` | Search text plus references to official version, artifact, page, heading, table and row where present. Identical chunk bodies retain their separate citations. |
| `kb_domain`, `kb_category`, `kb_chunk_category` | Original taxonomy and candidate classifications. |
| `kb_fact` | Common typed dimensions for programmes, fees, seats, placements, cutoffs, schemes, rules, contacts and schedules. Exact values use PostgreSQL `numeric`. |
| `kb_embedding` | One 384-dimensional vector per chunk and embedding configuration. |
| `kb_issue`, `kb_run` | Reviewed gaps, discrepancies and reproducible publication checkpoints. |

Alembic revision `0002_knowledge` adds the schema after `0001_vector`. The application uses SQLAlchemy relations and parameterized SQL. Numeric validation checks nonnegativity, integral seats and ranks, valid percentiles, recognized fee headers, and approved tuition plus development totals. Dates and cycles follow the evidence. Source-specific importers can preserve archived scheme conditions or provisional statistics without confirming their current applicability.

Ordinary chunks use a 380-token budget and retain page, heading and labelled table rows when available. Merged or ambiguous table layouts retain original evidence for review. The IDs include processing configuration and document identity. Exact extracted duplicates share chunks within the same year and exam context. Each official citation retains its own URL and artifact. The local SQLite cache reuses vectors by model configuration and chunk content hash and commits each completed inference batch. Publishing takes a transaction lock and atomically advances the active snapshot. Previously published inactive rows remain available by explicit version when their evidence was eligible.

## Embeddings and retrieval

Selected multilingual E5 small at revision `614241f622f53c4eeff9890bdc4f31cfecc418b3` with ONNX CPU inference, 384 dimensions, attention-mask mean pooling and unit normalization. Separate `query:` and `passage:` prefixes reproduce the model's training convention. The local package and weights are pinned. BGE-M3 offers multilingual 1,024-dimensional vectors and longer inputs at a higher resource cost. Gemini's hosted embedding option would transmit evidence to an external provider and was left deferred. [Multilingual E5 small](https://huggingface.co/intfloat/multilingual-e5-small) · [BGE-M3](https://huggingface.co/BAAI/bge-m3)

PostgreSQL uses `simple` full-text tokenization and `kb_chunk_fts` GIN indexing. Unicode and explicit identifier matching preserve leading zeros, code suffixes and Devanagari digits. The `kb_embedding_cosine` HNSW index supports cosine search. Exact evidence filters are applied before ranking. Reciprocal Rank Fusion combines keyword, semantic and identifier ranks. Topic authority adds a bounded boost for MMCOE institutional evidence, CET admission rules, NTA JEE information, MahaDBT schemes or FRA approved fees. Structured retrieval returns exact values and prefers the applicable authority. Same-key conflicting values stay available with an explicit status. [pgvector](https://github.com/pgvector/pgvector)

`KnowledgeService.search(SearchRequest)` is available through the CLI and in FastAPI at `app.state.knowledge` when database settings are configured. `mode` accepts `structured`, `keyword`, `semantic` or `hybrid`. Structured queries need typed filters such as `fact_kind`, choice code, programme, route, round, category, fee type or scheme. Requests can also scope source, year, exam year, language, document version, verification status and taxonomy. An exact requested year is isolated. `latest_available` selects dated evidence and returns its actual year. Optional explicitly requested historical versions retain their original citation. `SearchResponse` carries availability, actual years, result type, source family, original and resolved URL, artifact and version, page and section, review status, and candidate scores or exact records. Scores describe relevance. A database or model failure is reported as `service_unavailable`.

## Reproduce, verify and update

Run these from the existing Windows checkout. The optional Compose override binds the database to `127.0.0.1` using `POSTGRES_HOST_PORT`. Set `POSTGRES_PORT` in the host shell if that published port differs from 5432. The CLI reads the local root `.env` and accepts environment overrides.

```powershell
Set-Location 'C:\Users\Atharva\Documents\Codex\2026-12-06\ge\MMCOE-Vector'
docker compose -f compose.yaml -f compose.knowledge.yaml up -d --wait db backend
docker compose exec -T backend alembic upgrade head
docker compose exec -T backend alembic current
Set-Location backend
..\.venv\Scripts\python.exe -m pip install -r requirements-knowledge.lock
..\.venv\Scripts\python.exe -m app.knowledge prepare --threads 4
..\.venv\Scripts\python.exe -m app.knowledge audit
..\.venv\Scripts\python.exe -m app.knowledge embed --threads 4 --batch-size 16
..\.venv\Scripts\python.exe -m app.knowledge load
..\.venv\Scripts\python.exe -m app.knowledge status
..\.venv\Scripts\python.exe -m app.knowledge evaluate --limit 5
```

For a fresh model cache, place `onnx/model_qint8_avx512_vnni.onnx` and `onnx/tokenizer.json` from the pinned model revision inside `data/processed/model-cache`. The model loader verifies both SHA-256 hashes before using the files. The prepared corpus and resumable vector cache are under `data/processed/knowledge`. To update, add approved source versions with the Phase 1 collection process, rerun `prepare`, verify with `audit`, rerun `embed` to reuse unchanged vectors, then run `load` and `status`. Failed embedding batches can be resumed from the completed local cache. Failed database loads roll back. A representative `prepare --sample 3` writes a separate local sample. [Pinned model files](https://huggingface.co/intfloat/multilingual-e5-small/tree/614241f622f53c4eeff9890bdc4f31cfecc418b3/onnx)

For private backups, run `docker compose exec -T db sh -ec 'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Fc -f /tmp/mmcoe-phase2.dump'`, then `docker compose cp db:/tmp/mmcoe-phase2.dump ./data/processed/mmcoe-phase2.dump`. Preserve the separately ignored corpus and hash-verified configuration. Verify a restore only in a separately created disposable database with the same extension version using `pg_restore --exit-on-error --no-owner --dbname=<disposable-db>`. Keep backups private and preserve the existing Compose volume during ordinary starts and stops.

## Persisted knowledge base and verification

The existing Compose volume accepted `0002_knowledge`. Live PostgreSQL reported pgvector `0.8.7`, both expected indexes, and 137,003,008 bytes of knowledge tables and indexes. The persisted snapshot contains 683 active versions, 19,345 active chunks, 19,345 compatible 384-dimensional vectors, 20,635 evidence references and 352 classified documents. The local inference cache generated 13,051 unique eligible passage vectors. Repeated passages reused a vector and kept their separate citations. One privacy-screened cache entry was removed before publication. All eligible chunks have a vector. The source audit and SQL checks found zero quarantined paths and zero invalid active evidence links.

The database holds 246 structured records. These include 80 cutoffs, 36 intake records, 12 seat-matrix records, 19 vacancy records, 36 approved fee components or totals, three hostel fee records, 18 programme offerings, four schedules, one deadline and two official contacts. It also holds 22 placement observations, five partial eligibility records and eight review-only scholarship records. The actual structured suite passed all 13 cases, with valid citations for returned results and no cross-year substitutions. The live conflict test retained both contradictory values and wrote a discrepancy record. An unchanged repeat load was verified on a representative disposable database.

The benchmark uses 141 prompts across 47 categories. The held-out split has 76 answerable and 18 no-evidence queries. Ground truth identifies the expected official source. Median ranking latency excludes the precomputed query embedding batch, which took 2.86 seconds for 141 queries in the baseline run.

| Retrieval | Held-out Hit@5 | MRR | Median latency | No-evidence empty |
| --- | ---: | ---: | ---: | ---: |
| Keyword baseline | 14/76 (18.4%) | 0.096 | 201.0 ms | 0/18 |
| Semantic baseline | 24/76 (31.6%) | 0.220 | 132.1 ms | 0/18 |
| Hybrid baseline | 22/76 (28.9%) | 0.225 | 312.4 ms | 0/18 |
| Hybrid with title reranking and document diversity | 34/76 (44.7%) | 0.340 | 315.3 ms | 0/18 |
| Hybrid with metadata candidates, vocabulary aliases and exam-note scoping | 44/76 (57.9%) | 0.430 | 329.0 ms | 4/18 |

The final hybrid configuration improved development Hit@5 from the first metadata variant's 15/38 to 22/38 before its holdout run. Metadata retrieval is enabled by default for hybrid mode. Tests also confirmed that the 2027–28 exam-only notice is excluded from explicitly scoped admission requests in all 18 mode/query combinations. Open-ended unsupported questions can still retrieve tangential evidence. The 90% Hit@5 target and broad no-evidence handling remain unmet. Evaluation recorded zero service failures and duplicate result IDs.

The final held-out hits were 18/25 in English, 4/5 in Hindi, 12/17 in Roman Hindi, 2/4 in mixed Hindi, 3/14 in Marathi, 1/3 in Roman Marathi and 4/8 in mixed Marathi. Several groups are small. Marathi remains the clearest retrieval weakness in this set.

The implementation commit `516556c` passed all four GitHub Actions jobs. Local frontend lint, formatting, type checking, three unit tests, production build and browser-to-backend smoke also passed. The retrieval follow-up passed nine knowledge and two live PostgreSQL tests. [GitHub Actions implementation run](https://github.com/Atharva2007create/MMCOE-Vector/actions/runs/48055592474)

## Targeted retrieval remediation

The starting commit `3894c67` was synchronized on `master` and all four CI jobs passed. The live database retained 246 structured records, 19,345 compatible vectors and zero quarantined paths or invalid active evidence links. The original benchmark and its saved baseline remain intact. [Starting CI run](https://github.com/Atharva2007create/MMCOE-Vector/actions/runs/48094502176)

The baseline diagnostic queried up to 30 results and confirmed that all 76 answerable comparison cases had an indexed expected source. The expected source appeared at ranks 6–10 for six, 11–20 for nine and 21–30 for three. Thirteen expected sources fell outside the returned 30. That diagnostic used its own ranking run and the original published Hit@5 remains 44/76. Generic CET and college pages competed with narrower official titles. Language and programme terms sometimes failed to bring the right document into the top group. Static notices also ranked for live requests that the archive could never confirm.

Three bounded passes used the existing corpus and model. The first introduced rare-term weighting for official titles and paths, weighted section headings, multilingual institutional aliases and explicit confirmation-required behavior. It scored 32/38 on development Hit@5 and 8/9 on development abstention. The second strengthened document diversity, year and programme signals, and the distinction between entrance-examination and admission brochures. It scored 37/38 and 9/9 on development. The third extended live-inventory detection to vacant-seat and vacant-room wording. It passed all 18 comparison no-evidence cases while leaving ranking unchanged. Explicitly structured hybrid requests only return records that satisfy the typed scope. An unanswered request can return `confirmation_required` with an empty evidence list. Contradictory exact values remain visible as conflicting evidence.

| Metric | Starting comparison | Final comparison |
| --- | ---: | ---: |
| Answerable Hit@5 | 44/76 (57.9%) | 69/76 (90.8%) |
| Native Marathi Hit@5 | 3/14 (21.4%) | 11/14 (78.6%) |
| Correct no-evidence handling | 4/18 (22.2%) | 18/18 (100%) |
| Mean reciprocal rank | 0.340 | 0.670 |
| Median retrieval latency | 329.0 ms | 333.9 ms |
| Exact structured checks | 13/13 | 13/13 |
| Future-CAP checks | 18/18 | 18/18 |

Across all 141 original prompts, including development, final answerable Hit@5 was English 38/38, Hindi 8/8, Roman Hindi 21/22, mixed Hindi 7/8, Marathi 18/21, Roman Marathi 5/6, and mixed Marathi 9/11. The final query embedding batch took 2.34 seconds, separate from retrieval latency. The evaluation recorded zero service failures and duplicate result IDs. The Marathi comparison result fell 1.4 percentage points short of the additional 80% aim.

The original comparison set had already been inspected before remediation. The frozen independent set in `config/sources/retrieval-validation.json` scored 13/14 on live cases. Document Hit@5 was 6/7 (85.7%), exact facts were 2/2, and unavailable cases were 5/5. A separate disposable PostgreSQL conflict check passed for both exact structured and hybrid modes. The one document miss asked in Roman Hindi for the college's official scholarship page. That page has four active chunks. The first 12 results contained other scholarship material and omitted the requested institutional page. Its label remains unchanged. The repeat comparison clears 90% while the independently frozen document sample falls below it, so P2-44 remains open.

No chunk text changed and no document embedding was regenerated. Read-only fingerprints matched before and after for all 19,345 chunk hashes, 19,345 stored vectors and 246 facts. Zero invalid active citations and zero quarantined paths remained. Rerun the bounded final assessment from `backend` with `python -m app.knowledge.remediation --final`. The original reports, new diagnostic results and fingerprints remain in the ignored `data/reports` directory.

All 28 targeted backend, retrieval and live disposable PostgreSQL tests passed. Ruff lint and format checks passed. The frozen validation dataset's SHA-256 at evaluation was `d5a63a348a516093b0a5391954786616e9c9b4f9c9e30965a235f429a7d3c63f`.

## Final independent retrieval validation

At the synchronized baseline `3e2d5ad`, the Roman-Hindi query already expanded `chhatravritti` to `scholarship`. Whole-word matching missed the plural `Scholarships` in the college catalogue title and URL. The catalogue had four active chunks covering institutional notices and scholarship portal links, but did not enter the first 30 results. The returned candidates included unrelated research schemes and individual award documents. The correction expands the singular to the plural for institutional searches. MahaDBT scheme, eligibility and benefit queries retain their existing retrieval scope. [Baseline CI](https://github.com/Atharva2007create/MMCOE-Vector/actions/runs/48099422834)

The earlier document set, which had already been inspected, improved from 6/7 to **7/7**. The scholarship catalogue ranked second. The full earlier validation set passed 14/14. The original comparison remained **69/76 (90.8%)** overall and **11/14 (78.6%)** in native Marathi. All 18 missing-evidence checks, 13 exact structured checks, 18 future-CAP checks and the disposable PostgreSQL conflict tests passed again.

The new frozen set `config/sources/retrieval-validation-final.tsv` passed **28/30 (93.3%)** at source-level Hit@5, exceeding the 27/30 threshold. Its labels were frozen before evaluation. Each accepted URL fragment was verified against the active local archive. Cases allowed alternate official sources when they supported the same requested information. The evaluated file SHA-256 was `59489b5e2604f74b5c57cd38be37d56d47186665ca6e5f6c2229741b295386ed`. Removing one trailing space from the comment header changed the committed file hash to `76939356051f93d8af6862ed5f14d6271833dcd2b768896a833efb03e4defb28`. All query and label rows are identical.

| Language form | New frozen Hit@5 |
| --- | ---: |
| English | 5/5 |
| Hindi | 4/4 |
| Marathi | 4/6 |
| Roman Hindi | 5/5 |
| Roman Marathi | 5/5 |
| Mixed-language | 5/5 |

The two native-Marathi misses concerned sports facilities and the admission enquiry cell. Scholarship pages displaced the sports facilities page, and admission manuals displaced the enquiry cell. The smaller Marathi sample leaves uncertainty about consistency across native Marathi phrasing. All reported document citations passed active-reference checks.

Thirty targeted tests passed, including disposable PostgreSQL coverage for conflict and exact-scope behavior. Read-only fingerprints for the 246 facts, 19,345 chunks and 19,345 vectors matched the previous checkpoint. The existing volume and embedding model were retained, zero document vectors were regenerated, and there were zero active links to quarantined paths or invalid evidence. Run the same final assessment from `backend` with `python -m app.knowledge.remediation --closure`. Results are saved to `data/reports/phase2-remediation-closure.json`.

## Source limitations

- Working-professional fees, incomplete historical route-specific and round/category evidence, and final 2027–28 CAP and approved fee publications remain Phase 1 deferrals. Historical reports preserve the year and route they actually describe.
- Legacy DTE scholarship conditions remain review-only. Current entitlements and programme-specific application deadlines require the applicable MahaDBT 2.0 scheme evidence.
- Placement figures use the report's own cohort dates and markings. Ongoing values remain review-only. Hostel deposits and bundled mess charges retain separate fee components.
- Structured rules and schedule coverage depend on recognized official layouts and verified reviews. Missing categories, potentially personal material and ambiguous table extractions remain out of confirmed retrieval.

## Acceptance ledger

All 48 requirements have supporting acceptance evidence subject to the final closure commit being synchronized and its matching GitHub Actions run passing. Phase 3 requires separate authorization.

| ID | Status | Evidence |
| --- | --- | --- |
| P2-01 | PASS | Verified local and remote `master` at `2e9020d`. |
| P2-02 | PASS | Closure CI green and local evidence handover validated. |
| P2-03 | PASS | Existing phase files, corpus and volume retained. Frontend regressions passed. |
| P2-04 | PASS | Actual manifest, file and processing counts recorded above. |
| P2-05 | PASS | All 734 Phase 1 references validated and supplement originals hash-checked. |
| P2-06 | PASS | Prepared snapshot audit found zero quarantined file references. |
| P2-07 | PASS | CLI stages rebuild from the local corpus without network collection. |
| P2-08 | PASS | Cleaning and context retention covered by data processing tests. |
| P2-09 | PASS | Unicode text and available original language metadata carried through. |
| P2-10 | PASS | Extracted identities and citations retained independently. |
| P2-11 | PASS | Historical versions and previous-version references prepared. |
| P2-12 | PASS | Original 15 domain IDs retained. |
| P2-13 | PASS | Original 47 categories retained. |
| P2-14 | PASS | Canonical consecutive-year validation avoids defaulting unknown cycles. |
| P2-15 | PASS | URL, resource, hash and version carried through evidence links. |
| P2-16 | PASS | Alembic schema and SQLAlchemy knowledge table model implemented. |
| P2-17 | PASS | Target database migrated to `0002_knowledge`. |
| P2-18 | PASS | Live database held 18 programme offerings, four schedules and one deadline. |
| P2-19 | PASS | Live database held 80 cutoff records. Exact tests verified historical values and missing rounds. |
| P2-20 | PASS | Live database held 36 intake, 12 seat-matrix and 19 vacancy records. |
| P2-21 | PASS | Live database held 36 approved fee and three hostel fee records. |
| P2-22 | PASS | Live database held eight scheme and condition records with review-only applicability. |
| P2-23 | PASS | Archived rule headings, deadlines and official email evidence prepared. |
| P2-24 | PASS | Aggregate placements, institution and accommodation evidence processed. |
| P2-25 | PASS | Numeric range, identifier and fee checks tested. |
| P2-26 | PASS | Local normalization retains source pages and headings. |
| P2-27 | PASS | Bounded chunks and labelled table rows exercised. |
| P2-28 | PASS | Full snapshot audit linked all 19,345 chunks and 246 facts. |
| P2-29 | PASS | Local E5 selection, alternatives and pins documented. |
| P2-30 | PASS | Local encoder and reusable embedding interface implemented. |
| P2-31 | PASS | 13,051 unique eligible vectors cover all 19,345 active chunks. |
| P2-32 | PASS | A genuine model result verified as 384-dimensional and normalized. |
| P2-33 | PASS | Live 384-dimensional vectors, cosine retrieval and both indexes verified. |
| P2-34 | PASS | Parameterized PostgreSQL FTS retrieval implemented. |
| P2-35 | PASS | Local semantic scoring and pgvector query implemented. |
| P2-36 | PASS | Validated typed structured lookups implemented. |
| P2-37 | PASS | Rank fusion and hybrid evidence contract implemented. |
| P2-38 | PASS | Subject-specific authority rules included in ranking. |
| P2-39 | PASS | All 13 exact cases isolated requested years and all 18 future-admission mode/query checks returned the expected unavailable state. |
| P2-40 | PASS | Typed result contract and deterministic candidate ranking implemented. |
| P2-41 | PASS | 18/18 comparison abstentions, 18/18 future-CAP checks, 13/13 exact checks and live conflict handling passed. The independent unavailable cases also passed 5/5. |
| P2-42 | PASS | Local cache resume test and transactional update path implemented. |
| P2-43 | PASS | Saved corpus and live database verified. Zero quarantined paths or invalid active evidence links were found. |
| P2-44 | PASS | New frozen validation passed 28/30 (93.3%). The original comparison stayed at 69/76 and the earlier document regression passed 7/7. |
| P2-45 | PASS | Multilingual results are published by script and language, including a 3/14 to 11/14 improvement on native Marathi comparison queries. |
| P2-46 | PASS | Baseline CI passed all four jobs. The closure correction passed 30 targeted local tests, including live disposable PostgreSQL integration. |
| P2-47 | PASS | Actual database counts, benchmarks, limitations and handover recorded above. |
| P2-48 | PASS | Baseline `3e2d5ad` was synchronized and verified green. Final closure also requires the associated CI run for this correction to pass. |

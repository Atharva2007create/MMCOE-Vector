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

## Verification checkpoint

The target database accepted `0002_knowledge` and reported pgvector `0.8.7` and both expected indexes. Host HTTP readiness returned `database_ready: true`. The test checkpoint passed 40 backend and ingestion tests and both live integration tests on a disposable PostgreSQL database. Three frontend tests, frontend lint, formatting, type checking, build and Compose configuration passed. The snapshot audit found zero quarantine matches and linked all 19,345 chunks to official evidence. Local model smoke checks returned a 384-dimensional unit-normalized vector and ranked the correct contact page first among three official documents for six multilingual query variants. That small check has different scope from the full retrieval benchmark.

The benchmark defines 141 query prompts for all 47 categories, with 47 development and 94 held-out examples, plus separate structured checks for exact numerics and deliberate missing years and routes. It compares all three document retrieval modes and reports results by language and split. Ground truth points to official source URLs where evidence is available. Benchmark quality targets remain subject to the live retrieval run.

## Source limitations

- Working-professional fees, incomplete historical route-specific and round/category evidence, and final 2027–28 CAP and approved fee publications remain Phase 1 deferrals. Historical reports preserve the year and route they actually describe.
- Legacy DTE scholarship conditions remain review-only. Current entitlements and programme-specific application deadlines require the applicable MahaDBT 2.0 scheme evidence.
- Placement figures use the report's own cohort dates and markings. Ongoing values remain review-only. Hostel deposits and bundled mess charges retain separate fee components.
- Structured rules and schedule coverage depend on recognized official layouts and verified reviews. Missing categories, potentially personal material and ambiguous table extractions remain out of confirmed retrieval.

## Acceptance ledger

This ledger records the conservative status at the checkpoint before the final database load and GitHub Actions verification.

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
| P2-18 | BLOCKED | Prepared course and scheduling rows await verified persistence. |
| P2-19 | BLOCKED | Prepared cutoff rows await verified persistence. |
| P2-20 | BLOCKED | Prepared intake and seat rows await verified persistence. |
| P2-21 | BLOCKED | Prepared approved fee and hostel rows await verified persistence. |
| P2-22 | BLOCKED | Prepared scheme records await database verification. |
| P2-23 | PASS | Archived rule headings, deadlines and official email evidence prepared. |
| P2-24 | PASS | Aggregate placements, institution and accommodation evidence processed. |
| P2-25 | PASS | Numeric range, identifier and fee checks tested. |
| P2-26 | PASS | Local normalization retains source pages and headings. |
| P2-27 | PASS | Bounded chunks and labelled table rows exercised. |
| P2-28 | PASS | Full snapshot audit linked all 19,345 chunks and 246 facts. |
| P2-29 | PASS | Local E5 selection, alternatives and pins documented. |
| P2-30 | PASS | Local encoder and reusable embedding interface implemented. |
| P2-31 | BLOCKED | Full eligible-corpus embedding job pending completion. |
| P2-32 | PASS | A genuine model result verified as 384-dimensional and normalized. |
| P2-33 | BLOCKED | Extension and indexes verified. Actual stored vector checks pending. |
| P2-34 | PASS | Parameterized PostgreSQL FTS retrieval implemented. |
| P2-35 | PASS | Local semantic scoring and pgvector query implemented. |
| P2-36 | PASS | Validated typed structured lookups implemented. |
| P2-37 | PASS | Rank fusion and hybrid evidence contract implemented. |
| P2-38 | PASS | Subject-specific authority rules included in ranking. |
| P2-39 | BLOCKED | Strict filter tests authored. Live verification pending. |
| P2-40 | PASS | Typed result contract and deterministic candidate ranking implemented. |
| P2-41 | BLOCKED | Live conflict and missing-evidence verification pending. |
| P2-42 | PASS | Local cache resume test and transactional update path implemented. |
| P2-43 | BLOCKED | Live persisted corpus and post-load privacy check pending. |
| P2-44 | BLOCKED | Live retrieval benchmark pending. |
| P2-45 | BLOCKED | Six-language-variant model smoke passed. Full evaluation pending. |
| P2-46 | BLOCKED | Local regression checkpoint passed. Live integration and new CI pending. |
| P2-47 | BLOCKED | Report and handover exist. Database and evaluation evidence pending. |
| P2-48 | BLOCKED | Final commit and associated remote CI pending. Phase 3 work has not begun. |

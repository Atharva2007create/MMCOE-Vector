# Stage 3C controlled retrieval pilot

The pilot reads the existing archive in a read-only PostgreSQL transaction. It compares the Stage 3B catalogue fallback, direct search over stored E5-small parents, direct search over context-enriched E5-small passages, and direct search over the same passages with E5-base. FRA queries use the existing verified fee row path in all four comparisons. No case labels enter the retrieval path. The fixture comes from the exposed Stage 3B set, and the final independent Phase 7 set remains reserved.

Use the existing knowledge archive and virtual environment. The E5-base assets are the official AVX512 VNNI int8 ONNX file and matching tokenizer from the pinned publisher revision. Place the two files in `data/processed/phase7-stage3c-e5-base`. `models.py` verifies both SHA-256 digests before inference. [Pinned publisher files](https://huggingface.co/intfloat/multilingual-e5-base/tree/d128750597153bb5987e10b1c3493a34e5a4502a/onnx)

```powershell
$env:PYTHONPATH = 'backend'
$bench = 'benchmarks/phase7-stage3c/pilot.py'
.venv/Scripts/python.exe $bench integrity
.venv/Scripts/python.exe $bench prepare
.venv/Scripts/python.exe $bench A
.venv/Scripts/python.exe $bench B
.venv/Scripts/python.exe $bench C
.venv/Scripts/python.exe $bench D
.venv/Scripts/python.exe $bench integrity
.venv/Scripts/python.exe benchmarks/phase7-stage3c/scorecard.py
```

`prepare` deterministically selects archive records before evaluating fixture coverage. The checked-in `pilot-fixture.json` records the selection and the prior cases outside the cohort. Reuse the checked-in fixture for an exact replay. The `checkpoints/` directory is local and ignored. Each matrix resumes across completed batches and rejects a mismatched cohort, input tokenizer or model. Each evaluation checkpoints completed case IDs and rejects mismatched fixture or scorer revisions. Keep separate copies of checkpoints before changing a candidate. `C2` and `D2` are alternate package-selection modes for a bounded follow-up on the selected model. They reuse the corresponding matrix.

Passage success requires the registered official version and a normalized literal marker in the original span. When the label specifies an FRA evidence ID, that ID must also match. Quote text is resolved from original archive offsets or the existing verified fee cells. Derived text and embeddings are experimental retrieval material. Result files contain ranks and timing, with no retrieved passage bodies.

## Continuation experiments

Run from the same retained archive after the four embedding comparisons have finished. `C` selects the existing enriched E5-small matrix.

```powershell
$env:PYTHONPATH = 'backend'
.venv/Scripts/python.exe benchmarks/phase7-stage3c/continuation.py C selection
.venv/Scripts/python.exe benchmarks/phase7-stage3c/continuation.py C rerank
.venv/Scripts/python.exe benchmarks/phase7-stage3c/overlap_probe.py
.venv/Scripts/python.exe benchmarks/phase7-stage3c/concurrent_probe.py
```

The continuation verifies baseline score parity before caching the frozen ordered pool. The reranking run reuses the selected pool, source scope and cached vectors. The reranker model card is the official E5-small card, with the local feature and weighting specification in `reranking.py`. Both the original and the normalized query are available within the reranking comparison. `concurrent_probe.py` runs the first 19 questions from the frozen pilot at one and five workers through the actual experimental methods. It is separate from the Stage 2 historical application reliability workload. [E5-small model card](https://huggingface.co/intfloat/multilingual-e5-small)

The archived A–D case results were recorded with the original benchmark code at `f47c9ca`. The continuation reads those results and validates them against the retained matrix and fixture. For a new A–D run with edited benchmark code, keep the original case checkpoints and use a distinct evidence location. The derived matrix identities allow reuse when model, corpus, input tokenizer and shape still match.

## Final private selection diagnostic

See the [frozen protocol](selector-protocol.md) and [measured diagnostic](selector-results.json). This experiment has no application route. It reuses the exact enriched E5-small pool and normalized prefix. Its developer English paraphrases belong only to the exposed benchmark. Its twenty requests have already been executed. Do not repeat them in CI.

The normal verification path uses the existing private checkpoints. The tests use a mock transport and never require an account. The offline scorer needs the retained archive, the exact local pool, the approved input snapshot and the one-shot request ledger. Run the scorer in a separate evidence copy to avoid replacing the original timings.

```powershell
$env:PYTHONPATH = 'backend'
.venv/Scripts/python.exe -m pytest -q benchmarks/phase7-stage3c backend/tests/test_groq.py backend/tests/test_knowledge.py backend/tests/test_document_evidence.py backend/tests/test_stage3b_documentary.py
.venv/Scripts/python.exe benchmarks/phase7-stage3c/selector_score.py
```

For reconstruction only, `selector_inputs.py` requires the already available tiktoken 0.13.0 o200k_base vocabulary. It checks the local matrix, fixture, code, candidate pool and live archive manifest before building an ignored input snapshot. The offline comparison without the developer paraphrases uses the same tokenizer. Keep the reviewed snapshot private. ID hashes resolve to an archive span and a whitespace-normalized literal extract. Inspect the entire proposed request, including distractors, before approving any egress. The selector uses the existing Groq qualification gate, credentials, endpoint, schema builder, completion limit, pacing and response headers. The signed-off request-map digest covers each complete body. The runner refuses a changed digest, a missing private Free Plan confirmation, or an existing ledger.

The ordered shortlist is an offline comparator. Groq sees those entries sorted by opaque ID. The label-side scorer reports selected anchors separately from the top five full windows after merging with D. A strict marker miss may still be equivalent evidence. Human review and the original label remain separate.

## Local scope and full-archive qualification

The two local replays in `scope_replay.py` read the saved D pools. The complete replay requires the corrected diagnostic and reuses its rows. Their signed inputs are documented in `scope-corrected.json` and `scope-pilot.json`. Neither path invokes a hosted service. Do not overwrite the recorded trials.

The supplemental builder only fills missing context representations. It checks the pilot gate, original matrix, source manifest and model. A local working matrix and progress manifest are stored under ignored `checkpoints/supplement/`. The working matrix must never be served directly. `full_confirmation.py` reconstructs the current archive mapping and applies a second privacy mask before creating any searchable structures. Each fresh question is matched with an exact active source and a literal supporting anchor, or the original fee cells. Only the query is visible during ranking.

```powershell
$env:PYTHONPATH = 'backend'
.venv/Scripts/python.exe benchmarks/phase7-stage3c/supplement.py
.venv/Scripts/python.exe benchmarks/phase7-stage3c/full_confirmation.py --verify
.venv/Scripts/python.exe benchmarks/phase7-stage3c/full_confirmation.py
```

Use the exact retained database, original local matrices and private checkpoints. A complete matrix is verified without re-encoding. The confirmation runner checks the source and fixture digests, resumes pending cases in order and records paired historical reliability runs. Each worker first checks the existing Stage 2 behaviour and then executes the local selector separately. The selector is isolated from live sessions. The intentional timeout is a separate read-only sleep on a test connection. No scoring run is triggered in CI.

# Phase 7I evaluation runners

Run from `backend` with the repository's existing knowledge runtime, retained archive, local database and `PYTHONPATH` pointing to `backend`. Preserve the frozen dataset under `data/reports/phase7h-component-scenarios.json`. Its SHA-256 is `9d911b07940812dff6dff889ca02cc06be68924df2e6ee2caef5d47fe62910a6`.

```powershell
$env:PYTHONPATH = (Get-Location).Path
$env:DOCUMENTARY_RAG = 'parallel'
..\.venv\Scripts\python.exe ../benchmarks/phase7h/run_components.py ../data/reports/phase7h-component-scenarios.json ../data/reports/phase7i-component-parallel.json
$env:DOCUMENTARY_RAG = 'baseline'
..\.venv\Scripts\python.exe ../benchmarks/phase7i/passage_recheck.py --reports ../data/reports --index ../data/processed/phase7i-index --alternate ../data/processed/phase7i-minilm
..\.venv\Scripts\python.exe ../benchmarks/phase7i/gold_generation.py baseline ../data/reports/phase7i-gold-baseline.json
..\.venv\Scripts\python.exe ../benchmarks/phase7i/gold_generation.py 4b ../data/reports/phase7i-gold-4b.json
```

The retrieval runner verifies the SHA-256 of the pinned [MiniLM tokenizer and AVX2 INT8 model](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2/tree/e8f8c211226b894fcb81acc59f3b34ba3efd5f42/onnx). Place the tokenizer at `tokenizer.json` and the AVX2 quantised model at `model.onnx` under the alternate model directory. Its index is bounded and separate from production. The passage recheck requires the original retrieval report and the local additions manifest. It reconstructs the original pre-import sample and validates its fingerprint before reusing its index. It queries retained parent passages within the shortlisted versions and uses gold version IDs solely for the separately scored oracle control. Run the two generation processes sequentially. The existing Phase 3 llama.cpp binary and Qwen baseline retain their existing paths and hashes. Place the pinned 2,075,618,016-byte [Qwen3 4B Q3_K_M GGUF](https://huggingface.co/bartowski/Qwen_Qwen3-4B-Instruct-2507-GGUF/tree/ae44f08e1392f39c0e474af10c3ff8355c8b6688) at `data/processed/phase7i-qwen4/model.gguf`. The runner verifies its hash before opening a loopback-only inference endpoint. Model weights, private archive material, and working traces stay in ignored data directories.

The reviewed scan manifest records the version, page, original file hash and transcribed excerpt. Its intended scope is historical source evidence only. Replaying the manifest against a database and archive with matching provenance is idempotent.

```powershell
..\.venv\Scripts\python.exe -m app.knowledge.archive_repair --reviewed ../benchmarks/phase7i/reviewed-scans.json --output ../data/reports/phase7i-archive-replay.json
```

The evidence comparison is an exposed diagnostic. The generator measures answer markers, requested output language and citation syntax, followed by labelled entailment probes. Those checks require independent review before claiming substantive factual correctness. The retained review packet has empty adjudication fields. Its public summaries contain case and evidence identifiers with personal excerpts excluded.

# Stage 3B evidence

Run from the repository root with the retained archive and existing virtual environment. The exposed fixture comes from Stage 2, and the retained Stage 3 engineering fixture is development-only material. The final independent Phase 7 suite remains reserved.

```powershell
$env:PYTHONPATH = 'backend'
$base = 'benchmarks/phase7-stage3b'
.venv/Scripts/python.exe "$base/audit_losses.py"
.venv/Scripts/python.exe "$base/metadata_parity.py"
.venv/Scripts/python.exe "$base/evaluate.py" combined "$base/checkpoints/combined-development.json"
.venv/Scripts/python.exe "$base/evaluate.py" hybrid "$base/checkpoints/hybrid-development.json" --group grounding --group old_native
.venv/Scripts/python.exe "$base/evaluate.py" catalogue_fallback "$base/checkpoints/catalogue-fallback-development.json" --group grounding --group old_native
.venv/Scripts/python.exe "$base/reliability_trace.py" metadata-batches-second
.venv/Scripts/python.exe "$base/summarize.py"
```

Use the same checkpoint paths to resume an unchanged experiment. Use separate paths for different candidate builds and for replays. The checked-in fixture was locked before evaluation. Its manifest contains literal archival references in the scorer only. Freeze it again only for a separately authorized, genuinely new qualification.

The public route remains on Stage 3. Batching was evaluated at 02b0eba and withdrawn from the public path after repeated reliability checks. The single frozen engineering attempt used catalogue_fallback on that exact commit. Preserve this evidence if a later run is authorized.

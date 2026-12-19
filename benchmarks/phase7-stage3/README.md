# Stage 3 retrieval checkpoints

Run from the repository root with the retained PostgreSQL archive. Keep the existing exposed fixture under `data/reports/phase7h-component-scenarios.json` and its original SHA-256. The Stage 2 `exposed350.json` checkpoint supplies historical production ranks. All searches use local software and retained official evidence.

The selected implementation was frozen at `8dc751c91748c9c9dabee6b8d6c549db99953544`. The Stage 3 engineering confirmation was frozen separately. Keep its original grades and checksum. It missed the gates and is now exposed. The final independent Phase 7 confirmation stays sealed.

```powershell
$env:PYTHONPATH = 'backend'
.venv/Scripts/python.exe benchmarks/phase7-stage3/audit.py
.venv/Scripts/python.exe benchmarks/phase7-stage3/evaluate.py benchmarks/phase7-stage3/checkpoints/candidate.json
.venv/Scripts/python.exe benchmarks/phase7-stage3/ablation.py
```

The audit and comparison scripts save progress atomically. Use the same paths to resume the same code and output. Use a separate path and record the revision for a different candidate. The previous engineering confirmation and the applicability cases are tracked in this directory. `results.json` records the first execution and scorecard. Detailed case checkpoints stay local.

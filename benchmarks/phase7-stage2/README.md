# Phase 7 Stage 2 reliability evidence

Run from the repository root with the existing local knowledge runtime and PostgreSQL archive. The scripts use the frozen exposed component fixture in `data/reports/phase7h-component-scenarios.json` and enforce its original SHA-256. The protected focused runner evaluates only the 136 IDs previously exposed in the Stage 1 checkpoint. Keep the separately gated fresh confirmation suite closed.

```powershell
$env:PYTHONPATH = 'backend'
.venv/Scripts/python.exe benchmarks/phase7-stage2/run.py reliability benchmarks/phase7-stage2/checkpoints/reliability.json
.venv/Scripts/python.exe benchmarks/phase7-stage2/regressions.py
.venv/Scripts/python.exe benchmarks/phase7-stage2/run.py exposed benchmarks/phase7-stage2/checkpoints/exposed350.json
.venv/Scripts/python.exe benchmarks/phase7-stage2/plans.py benchmarks/phase7-stage2/checkpoints/plans.json
```

Use the same output path to resume an interrupted run. The exposed and focused checks save each case atomically. Reliability saves each completed run. The checkpoints reject a different execution code fingerprint. Use a distinct output path for diagnostic replays and preserve the original attempts. The plan probe is read-only. It temporarily gives the original query extra time to finish for comparison in its own database transaction.

The tracked result summary retains counts, case IDs, judgments and execution timings. Ignored checkpoints retain the detailed diagnostics. Use a disposable PostgreSQL database for the automated integration suite. The recovery fixture cancels its own read and terminates only its dedicated test connection.

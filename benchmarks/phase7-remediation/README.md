# Phase 7 remediation evidence

The historical benchmark remains under `benchmarks/phase7`. Its immutable labels and grading remain the basis of both historical results. Use those results only for regression comparisons after the exposed questions informed the fixes.

The separately authored `confirmation/` dataset provides an automated generalisation check. The confirmation grader checks the expected archived source version, active citation links and, for numeric claims, the exact fact and typed decimal. A supported number cannot pass merely because an unrelated block repeats it. The mechanical descriptive check requires the labelled assertion to appear in a cited block. Human adjudication is still needed for paraphrases, missing conditions, alternate official evidence, broader behaviour, and claims outside the label.

Run the relevant commands from `backend` against the retained local Phase 7 database. The checkpoint directory names below distinguish the historical, confirmation and review evidence.

```powershell
..\.venv\Scripts\python.exe -m app.chat.phase7_trace --checkpoint ../data/reports/phase7r-final.json
..\.venv\Scripts\python.exe -m app.chat.phase7_trace --confirmation --dataset ../benchmarks/phase7-remediation/confirmation/scenarios.jsonl --checkpoint ../data/reports/phase7r-confirmation.json
$env:PYTHONPATH = (Get-Location).Path
..\.venv\Scripts\python.exe ../benchmarks/phase7-remediation/export.py --before ../data/reports/phase7r-baseline.json --after ../data/reports/phase7r-final.json --audit ../data/reports/phase7r-audit.json --confirmation-dataset ../benchmarks/phase7-remediation/confirmation/scenarios.jsonl --confirmation-results ../data/reports/phase7r-confirmation.json --summary-dir ../benchmarks/phase7-remediation/results --review-dir ../data/reports/phase7r-review
```

The baseline trace was collected on the original implementation. Reproduce it from that revision with the runner supplied alongside this remediation. Checkpoint hashes prevent continuation with a different commit, code diff or dataset.

The versioned exports show denominators and per-case outcomes. Full benchmark traces and the review queue stay in the ignored `data/reports` directory. The review queue records the labelled question, archived citation locator, structured fields, response and unanswered human judgement fields. Review disputed rows against retained official evidence and record both the adjudicator and the supporting or conflicting passage. Keep claim verification separate from source resolution and citation-reference integrity.

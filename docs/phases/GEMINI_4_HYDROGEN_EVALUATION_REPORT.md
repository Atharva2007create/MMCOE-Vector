# Gemini 4 Hydrogen private evaluation

The private SDK adapter now uses the Google Gemini Developer API and requests `gemini-4-hydrogen`. The public admissions application continues to use deterministic responses. The model migration does not touch retrieval, embeddings, the database schema, the query planner, the frontend, or the existing evidence validation rules. [Official model](https://aistudio.google.com/models/hydrogen) · [Developer API terms](https://aistudio.google.com/docs/terms)

## Evaluation setup

The operator confirmed adult developer use and disabled billing for the AI Studio project. The runner accepts only an explicitly confirmed key from an unbilled project. It uses the dedicated private `MMCOE_HYDROGEN_FREE_TIER_API_KEY` setting, makes a single direct SDK request per case and stops immediately on HTTP 429. The project owner verifies billing status in AI Studio because the API key itself does not prove the billing tier. The runner has no billing setup, paid fallback, alternate model, applicant data or integration with web startup. It submits only seven frozen synthetic questions, two verified public excerpts, and the existing prompt and response schema. [Google billing guide](https://aistudio.google.com/docs/billing) · [Project quotas](https://aistudio.google.com/rate-limit)

The benchmark uses the same scorer and evidence ID as the saved Qwen comparisons. Hydrogen uses medium thinking, a 1,024-token combined output and thinking allowance, and the same nominal 36-second timeout as the old screen. Qwen ran locally with no thinking and an 88-token visible allowance. Reported wall latency includes errors and excludes deliberate pacing. Citation compliance means valid JSON, the correct supplied `E1` evidence ID, and no URL in answer text. Grounding requires each returned claim to be supported by the provided excerpt. A correct evidence ID or factual marker alone is insufficient.

For a later authorised run, set the dedicated key in the ignored root `.env` and use a new ignored output path. Confirm the project remains unbilled before invoking the runner. Never paste keys into chat or include them in logs.

```powershell
$env:PYTHONPATH = 'backend'
.venv\Scripts\python.exe benchmarks\phase7j\hydrogen_screen.py data\reports\hydrogen-seven-new.json --confirm-unbilled-adult-project
```

## Regression checks

The backend suite passed 244 tests and skipped 31 environment-gated tests. Targeted chat and SDK checks passed 34/34. The frontend passed 10/10. Chromium reached the live backend and the chat availability endpoint after network access was granted. Pip, Ruff lint and Ruff formatting checks passed. The frozen benchmark fixtures and scorer are unchanged. The database-backed archive suite initially passed 38/39. Its English scholarship case returned service unavailable from the deterministic path. The same case passed on isolated replay. Both outcomes are recorded.

## Genuine seven-case result

Seven requests were attempted on the confirmed unbilled project. No HTTP 429 was observed. The SDK returned the exact model identity `gemini-4-hydrogen` on all four completed responses. Recorded cost was US$0. The first-pass output is retained in the ignored `data/reports/hydrogen-seven.json`. No failed case was retried and no alternate provider was used.

| Metric | Qwen 1.5B | Qwen 4B | Gemini 4 Hydrogen |
| --- | ---: | ---: | ---: |
| Frozen strict automated score | 1/7 | 1/7 | 4/7 |
| Required factual markers | 5/7 | 1/7 | 4/7 |
| Valid JSON and correct evidence ID | 4/7 | 1/7 | 4/7 |
| Complete factual answer among valid citation-compliant responses, reviewed against the excerpts | 3/4 | 1/1 | 4/4 |
| Fully supported among those responses, including partial answers | 4/4 | 1/1 | 4/4 |
| Timeouts | 0/7 | 6/7 | 1/7 |
| Other transport errors | 0/7 | 0/7 | 2/7 |
| Median attempt latency | 16.56 s | 36.01 s | 10.55 s |

The engineering review found no unsupported claims in the four Hydrogen answers. Native Hindi and Roman Hindi correctly gave AICTE and 2006. Roman Marathi and mixed Marathi correctly gave INR 78,261 tuition and INR 11,739 development for MMCOE M.Tech in 2026–27. All four met the requested language and script. The English case timed out. Native Marathi and mixed Hindi returned transport errors with no answer. Their factual correctness and grounding are unscorable, while the frozen all-case score counts them as failures. Qwen 1.5B had one citation-compliant answer with only the tuition component. Its three malformed outputs remain failures even where amounts were visible. This is an engineering review of two public evidence items, with no independent annotation or broader generalisation claim.

| Frozen input form | Result | Wall latency |
| --- | --- | ---: |
| English | Timeout | 38.49 s |
| Native Hindi | Pass | 11.72 s |
| Native Marathi | Transport error | 20.53 s |
| Roman Hindi | Pass | 7.46 s |
| Roman Marathi | Pass | 8.11 s |
| Mixed Hindi | Transport error | 4.82 s |
| Mixed Marathi | Pass | 10.55 s |

Median latency across completed Hydrogen responses was 9.33 seconds. For those four responses the API reported 4,699 total tokens, including 2,992 thinking tokens. Usage was unavailable for failed requests. The 36-second SDK timeout bounds transport operations, while measured wall latency also includes client setup.

# Phase 7 Stage 4 — CET archive navigation

Private development replay against 5b81699. No public routing changes, policy exceptions, paid inference, corpus writes or Stage 5 work.

| Frozen check | directory | portal |
|---|---:|---:|
| Grounding | 35/70 | 36/70 |
| Literal claim | 35/70 | 36/70 |
| Required source | 52/70 | 53/70 |
| Expected status | 56/70 | 57/70 |
| Parameters | 65/70 | 65/70 |
| Intent | 70/70 | 70/70 |
| Behaviour | 70/70 | 70/70 |
| Four panels | 240/280 | 241/280 |

Only grounding-05 changed. The same heading identified multiple CET portals. The earlier directory could only list MMCOE destinations. For a generic navigation request, the candidate now offers clearly labelled official FE and ME portal paths by academic cycle, checks the host year against source metadata, and excludes redirects and parameterized links. Seven alternatives were shown. This is neither unique disambiguation nor authority for current admissions. An optional second department preview was trialled during timing and removed because it changed no answers. No fixture, evaluator or threshold changes.

## Why the remaining cases stay open

- 17 cited the required version but missed the exact text. 14 had the literal in the pool and three did not. These are page-location requests. Appending arbitrary table rows and personal details would be unsafe or irrelevant. Independent adjudication of relevance and completeness remains open.
- 20, 33, 48 and 54 involve alternate paths, redirects or a different cycle. The previously established version and redirect guards remain active.
- 21, 28, 34, 36 and 43 need clarification of contradictory or ambiguous scopes. 37 is excluded by course scope. 38, 44, 49, 52, 58 and 59 have no releasable rows in the audited archive. 68 names only a generic browser action. These 13 missed both status and required source.
- Parameter cases 21, 28, 35, 42 and 49 require seat retention to satisfy the current context scorer. A one-turn parse and a saved conversation context serve different purposes. Personal information remains suppressed.
- 68 unverified and two partially verified expected records remain subject to source review. The audit measures archived quotation linkage, not semantic correctness.

## Validation

Five-worker retrieval P95 in milliseconds moved from 793.85 / 893.92 to 662.75 / 699.26 overall, and from 1021.22 / 1299.68 to 1435.65 / 1360.72 on grounding. Both in-process runs stayed below the two-second gate. Zero response drift, service errors, logged execution failures or retained connections. The statement timeout remains two seconds.

Reproduce against the retained database and model in a fresh results location with backend and benchmarks/phase7-stage4 on PYTHONPATH. Run replay.py portal, clause_audit.main("directory", "portal"), concurrency.py portal and guard.py portal. For the final quotation and parameter checks, use directory_check.run("portal", PortalNavigator) under the existing refined_form detector patch. Keep all historical ledgers intact.

Final checks matched 260/260 fields in 70/70 direct parses. All 57 cited responses had linked quotations and 13 had no citations. No earlier passing check was lost. All previously passing cases preserved claim hashes, citation hashes and status. 181 selected tests passed, 30 integration cases were deselected and Ruff passed. Protected scores and database fingerprints matched the previous run, including Phase 3 154/154, Phase 4 140/140 and focused 18/18. Stage 4 remains open.

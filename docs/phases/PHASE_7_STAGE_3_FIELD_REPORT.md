# Phase 7 Stage 3 — Newer-source development diagnostic

**Private candidate only. Stage 3 remains open.** Compared with 5021e74 on the same 14 previously examined questions. These diagnostics have no formal acceptance threshold. Source families overlap prior work. This is development evidence only. No independent qualification, public chatbot changes, paid inference, database writes to the archive, new embeddings or fixture edits.

## Evidence and rank changes

The opening [live ledger](../../benchmarks/phase7-stage3c/transfer-results.json) had candidate fingerprints and ranks but no reusable position lists for these questions. A single local capture reconstructed the screened, deduplicated order. All 14 membership hashes and all opening document, pool and package ranks matched. Variants used the identical saved window lists and translations. A separate [frozen run](../../benchmarks/phase7-stage3c/field-results.json) checked the selected rule live.

Every row below corresponds to the matching clause-NN ID in the [unchanged fixture](../../benchmarks/phase7-stage3c/clause-probe.json). The version and chunk prefixes locate the exact official source and supporting clause in that case's `expect.evidence[0]`. Each archived URL and active version matched. Each clause was present in its chunk after whitespace normalization. All 14 parent records are **UNVERIFIED**. Archived matches are for retrieval scoring only and cannot authorize a current-admissions claim. No missed reference was classified as a privacy rejection.

Rank is the position of the first exact supported clause on the requested version after deduplication. Positions above 24 are outside the package. A dash means absent from the candidate pool. Pool is the original rank before the two private rerankers. A and B are initial body-only and source-aware rankings. C and D use the same field rules with contact-number exclusions, action normalization and version-tie protection. C uses the body and D adds source context. D was frozen before running the control panels.

ID | Version / chunk | Pool | Opening | A | B | C | D | Clause and selection evidence
---|---|---:|---:|---:|---:|---:|---:|---
01 | eb50cbd77060 / c89d5dfc4 |36|36|37|37|5|5|Online scrutiny upload devices. A and B displaced the target by one with a brochure mentioning a mobile number. C and D distinguish a device from contact details.
02 | 3d3a1190c2fc / 310f13810 |218|218|5|5|5|5|IoT lab room. Generic lab titles hid the numbered row. The translated subject and nearby lab abbreviation identify the room.
03 | 54e944aaad12 / 3bd1e5a09 |4|4|4|4|4|4|Motor control kit. Leading evidence retained.
04 | 5e197f7173b3 / 9e9d2cf5d |10|10|5|5|5|5|Software and project lab room. Nearby subject words distinguish rooms in a shared inventory.
05 | 24577e436fc7 / 8326e4787 |21|21|21|5|21|5|Hosteller and day-scholar rates. The numbered benefits row requires the matching scheme context.
06 | 2e99887e27db / 98534aeba |6|5|5|5|5|5|Secondary marks requirement. Earlier fifth-place recovery retained.
07 | 335fc3e854e3 / 59379c6d9 |18|18|5|5|5|5|Junior college income exemption. Qualitative limit wording counts without a currency amount.
08 | 3c86fc24ee5a / 69549760a |28|28|28|5|28|5|Minimum disability percentage. Subject normalization and same-version metadata distinguish similar eligibility rows.
09 | 59db949a2fd8 / e03d8e0b3 |70|70|70|70|70|70|Board allocation count. Another version at 17 contains identical normalized wording. The selector kept the original order on tied evidence. The required version stays outside 24.
10 | 6c2e6f8c8ee3 / 3d4513c8b |5|5|5|5|5|5|Subject allocations. Existing supporting row retained.
11 | 87cec0f0a44b / 6853eb789 |62|62|62|5|62|5|Eligible college types. The institution condition appears separately from the scheme name. Source context links the two.
12 | e6a13e2ce9a8 / 7a34eb6b2 |–|–|–|–|–|–|School marks minimum. A screened archive match exists, but the target version is outside document top 30 and none of the original, translated, sibling or extension lanes contributed its clause. Fixed-pool ordering cannot introduce the missing window.
13 | e8e88cdce561 / 1e5bcf14d |4|4|4|4|4|4|Training reimbursement seat applicability retained.
14 | e7834820cd8c / a2f5c1e5f |4|4|4|4|4|4|Renewal after failure retained.

A, B, C, D packaging counts were 9, 11, 10, 12 and top-five counts were 8, 11, 9, 12 respectively. Only A and B worsened an opening diagnostic rank (01, still outside 24). D recovered 01, 02, 08 and 11 into the package and additionally 04, 05 and 07 into the top five. All seven gains landed at fifth. No top-one improvement.

## Implementation and limits

[Private field selector](../../benchmarks/phase7-stage3c/field_selector.py) examines at most 320 already screened windows. It preserves the first four and can move one challenger to fifth. It combines field shapes, subject terms, same-version context, group identifiers and local room labels. It skips scheme navigation sections and leaves tied identical wording across different versions unresolved. The 24-window limit, privacy, source and applicability checks stay in force. The implementation never reads expected labels, URLs or case identifiers. No extra SQL, translation or model calls were added.

## Live regression checks

Scores are counts in the order document Recall@30 / document Hit@5 / candidate recall / package / passage Hit@5 / passage Hit@1. P95 includes active local translation, retrieval and selection. These are single panel runs under the existing CPU profile. Changes in wall time cannot be attributed solely to ranking.

Panel | 5021e74 | Frozen | Opening P95 ms | Frozen P95 ms
---|---|---|---:|---:
Newer 14 | 13/10/13/8/5/0 | 13/10/13/12/12/0 | 1694.28 | 1931.74
Engineering 70 | 66/65/68/68/68/21 | 66/65/68/68/68/21 | 3054.41 | 1586.82
Original 70 | 67/66/68/67/64/39 | 67/66/68/67/64/39 | 1747.79 | 1539.42
Older 70 | 70/67/69/69/64/50 | 70/67/69/69/64/50 | 1528.21 | 1245.32
Pilot 42 | 41/40/40/40/39/32 | 41/40/40/40/39/32 | 2310.53 | 1873.48

No control case changed document, candidate or supporting rank. No control panel lost a retrieval hit.

The selected rule was frozen at SHA-256 d14d2deedb343f041ab44c49f9b8c6c4a2d1dc51a5ac7ed3af8284fcc0679d98 before checking the controls. The [verification driver](../../benchmarks/phase7-stage3c/field_verify.py) used the live archive, existing index and local translator with OMP_WAIT_POLICY=PASSIVE and one OMP, OpenBLAS and MKL thread each. Completed ledgers are preserved. No further transfer panel was sampled.

All 266 live rows matched the saved candidate membership fingerprints. No automated privacy or explicit source conflict and no package over 24. The opening and closing database fingerprints matched. No database connections remained checked out. Targeted pytest passed 31 tests across test_field_selector.py, test_transfer_selector.py, test_focus_selector.py and test_scope_selection.py, including synthetic category selection, cross-version ties, navigation, scope, verification, disclosure and bounded scanning. Ruff lint and format checks passed.

The earlier five-user P95 misses (2460.46 and 2407.56 ms) remain unresolved. No concurrency retest or latency remediation in this narrow diagnostic. Engineering document Recall@30 remains 66/70. Original and older native Hindi document Hit@5 remain 8/10. C092 remains separate at 135/136. The public route is unchanged.

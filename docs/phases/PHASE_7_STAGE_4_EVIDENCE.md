# Phase 7 Stage 4 — Evidence bindings and separate task review

Starting point 232a2ac, candidate evidence. Private only. No public route, corpus, provider, grading threshold or expected-answer changes. All 280 exposed questions were paired by ID, expected version and question digest. No hosted inference. No Stage 5 work.

## Original scorecard

| Frozen metric | Portal | Evidence |
|---|---:|---:|
| Grounding | 36/70 | 36/70 |
| Literal match | 36/70 | 36/70 |
| Required source | 53/70 | 53/70 |
| Status | 57/70 | 57/70 |
| Parameters including retained context | 65/70 | 65/70 |
| Intent and behaviour, each | 70/70 | 70/70 |
| Four panels combined | 241/280 | 241/280 |

No check lost. Passing claim hashes, citation hashes and statuses preserved. The new controls did not recover a strict failure. They attach each selected archive excerpt to a request-local source, version, year, section, page, table, row, chunk, review status and exact body. Changes invalidate the binding. The selector clears the bindings after each request and explains when no publishable excerpt can be confirmed. None of this grants admission authority to archived text.

Trial bound lost case 11 by rejecting unsectioned table rows when the requested section is the document title. Trial binding restored that narrow exception but keyed several locations of a repeated chunk together, losing two options on 01. The final candidate binds the actual evidence objects separately. The optional dated activity experiment gave no strict gains and was removed. Earlier trial ledgers are retained for diagnosis only.

## Revised diagnostic scorecard

These are separate measurements of the same exposed cases. No new overall pass percentage or independent semantic verdict is inferred.

- 53/70 exact archived destinations with checked quotations, reference format, source boundary, language, form and accepted status. 35 provided a single destination, 18 included the required destination among alternatives. Three redirects share a destination but lack proven edition equivalence. One different version answered a conflicting year. The registry awarded no alias credit.
- 57/57 cited answers have linked quotations against active evidence. This checks original spans, titles, page and section. It does not certify that the full answer, translation or source selection satisfies the user. The 17 exact-source literal misses include eight single destinations and nine option lists. Fourteen had the literal in the pool, three did not. These need substantive review, not arbitrary extra text.
- 13 uncited cases. Five clarifications, six unavailable with no screened body in the expected record, one other unavailable, one out of scope. Review these separately from answers. No automatic pass for abstention.
- 70/70 direct parameter parses, 260/260 expected fields. 70/70 current-turn parameter checks excluding the retained-context field. Five correct seat lookups were withheld from conversation memory. The existing privacy rule remains enforced.
- Independent human adjudication pending for 70/70. The two duplicate pairs yield 68 distinct question/answer packets. Stage 4 and the separate Stage 3 blockers remain open.

## Registry and fixture audit

121 active versions in the expected and cited union. All 70 expected URLs passed the official-domain check and all 70 extractions matched retained hashes. 68 raw objects matched and two had no raw path. 68 expected records remain UNVERIFIED and two PARTIALLY_VERIFIED. No status was upgraded. This was a local archive audit, not a live republication or institutional sign-off.

Each expected literal exists in the archive. Only nine appear verbatim in the question, which alone cannot determine relevance. Eleven have no match passing the local privacy and injection screen. Two identical-prompt pairs require different versions. See evidence-registry.json, evidence-revised.json and evidence-audit.json for redacted per-case findings. The strict ledger's historical before flag is superseded for this comparison by the paired audit.

## Performance and protection

Retrieval P95 in ms, baseline to final. Single grounding 797.82 to 590.52. Five-user grounding 1435.65 / 1360.72 to 1007.65 / 1040.50. Five-user overall 662.75 / 699.26 to 755.02 / 609.44. Overall run one slowed. Service grounding 1016.07 / 1047.09 final. Both ready-process runs stayed below two seconds with no execution failures, service errors, checked-out connections or response drift. These are local timings excluding model preparation. Two hybrid calls per run are insufficient for general latency claims.

193 selected tests passed, 30 integration cases deselected. Two further ledger and ballot tests were added and the resulting 14-test module passed. Ruff passed. The seven edition controls passed. Protected results and database fingerprints matched, including Phase 2 retrieval 30/30 and exact 13/13, Phase 3 154/154, Phase 4 140/140, held-out 70/70, numbers 35/35, citations 220/220, safety 21/21 and focused 18/18.

## Reproduction and independent review

With the pinned local database, models, backend and benchmarks/phase7-stage4 on PYTHONPATH, use a separate checkout with fresh output paths. Run replay.py evidence, clause_audit.main("portal","evidence"), archive_registry.py evidence, concurrency.py evidence, guard.py evidence and task_review.py. Ledger writers refuse overwrites.

For actual independent review use task_review.py --blind locally. Keep the original labels, strict results and prior reviews hidden. Two independent reviewers each use a separate private CSV with columns review_key,intent_fit,claim_support,scope_year,completeness,privacy,language. Review every displayed answer against its applicable official source and conditions. For abstentions verify the reason independently, including alternatives. Rate each field pass, fail or unresolved. Unsupported assertions fail claim_support. Do not assume current applicability from archive presence. Keep evidence notes locally per REVIEW.md.

Run review_votes.py with the two paths and a third independent sheet for disputed fields. Missing reviews stay pending. Duplicate prompts with identical outputs share one vote. Report both distinct and panel-weighted counts. The tool cannot establish reviewer independence or replace a genuinely fresh source-family evaluation. No review sheets were supplied or simulated.

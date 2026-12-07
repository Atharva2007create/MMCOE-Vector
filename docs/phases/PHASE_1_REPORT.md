# Phase 1 implementation report

**PHASE 1 INCOMPLETE — REQUIRED WORK REMAINS**

The working collector has live archived evidence from all five approved authorities. Remaining priority years, routes and subject coverage prevent final acceptance. The retained artifacts can be read and re-extracted locally, with review required before Phase 2 use.

## Repository and baseline

The checkout is the existing MMCOE Vector repository at `https://github.com/Atharva2007create/MMCOE-Vector`. Phase 1 began on a clean `master` at `c224ff052ad894300219e9d51985555ce3bc95ce`, independently matched to origin at start. The existing FastAPI and Next.js runtime, Docker Compose, PostgreSQL migration and Phase 0 report were preserved. The closure commit is available via `git log -1 --format=%H -- docs/phases/PHASE_1_REPORT.md`. Check `git status --short --branch` and `git ls-remote origin refs/heads/master` for current sync. Windows Docker engine permission remains unrelated to this collector.

## Architecture and execution

The five configured source profiles share HTTPX transport, checked redirects, TLS, per-host pacing, bounded retries, content validation and durable manifests. Beautiful Soup, pdfplumber/PDFium, defusedxml and OpenPyXL implement source-format extraction. Dependencies are pinned separately in `backend/requirements-ingestion.lock`. HTML and table rows preserve Unicode, and PDF extracts preserve original page numbers. The local reports distinguish checked content, pending URLs, privacy restrictions and failed resources. No external AI service was used.

Ran bounded smoke, discovery, targeted and broader collect/resume passes, retries and offline HTML re-extraction. The initial discovery bug was fixed, and resume reused retained response hashes. The institute parser was corrected to preserve tables inside public HTML forms while removing form controls. Live collection exit 2 identifies unresolved inventory rather than a clean closure.

## Live results and years

| Source | Discovered | Collected | HTML | PDF | PDF pages | Tables | Raw rows | Failed | Restricted | Pending |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| MMCOE | 695 | 95 | 80 | 6 | 16 | 67 | 648 | 33 | 2 | 565 |
| MAHA_CET | 102 | 79 | 56 | 23 | 377 | 444 | 2328 | 4 | 6 | 13 |
| NTA_JEE | 18 | 16 | 13 | 3 | 118 | 56 | 1183 | 0 | 0 | 2 |
| MAHADBT | 61 | 60 | 59 | 1 | 11 | 197 | 4844 | 0 | 1 | 0 |
| MAHA_FRA | 5 | 5 | 5 | 0 | 0 | 4 | 633 | 0 | 0 | 0 |

Across the five sources, 881 URLs were inventoried, 255 collected, 37 failed, 9 restricted or excluded and 580 remain pending after the bounded passes. The above rows describe current resources and include partial extracts. There are 216 referenced distinct raw/sanitized objects (111,943,808 bytes) and 11,578,561 bytes of counted current extracts. Nine additional collected resources are XML sitemaps. The 33 PDFs in the scoped handover include one extract-only admissions brochure whose unretained pages were flagged for privacy review. Counts are derived from local manifests, not coverage estimates or validated admissions facts.

- **MMCOE** — institutional and admission pages, department/programme material, public support contacts, fee pages, and 2024–25 institutional cutoff and DSE material. Explicit year spans in the inventory extend from 2007–08 to 2026–27. Several scanned material types, including hostel documents, still need review. The college navigation/sitemap frontier is larger than the executed collection.
- **CET Cell** — official archive/index material from 2023–24 through 2026–27, institute summaries with code `06156`, 2026–27 CAP aggregate cutoff, seat matrices, vacancy and regulation evidence. 125 pages of the official recent technical admissions brochure were extracted after privacy filtering. The official externally linked 2023–24 first-year engineering portal returned HTTP 523. The 2027–28 CET PDF could not be text-extracted under the scan review rule. Earlier round, current-cycle and DSE/PG records remain incomplete.
- **NTA JEE Main** — original 2027 bulletin, FAQ and syllabus plus official web indexes. The year 2027 describes the examination cycle, separate from Maharashtra CAP years.
- **MahaDBT** — legacy public scheme evidence, including DTE tuition reimbursement, welfare schemes and accommodation allowances. The legacy notice points applicants to MahaDBT 2.0 for 2026–27. Legacy pages do not establish successor-cycle applicability. The retained successor homepage requires review before relying on specific scheme conditions.
- **FRA** — public engineering reports for 2025–26 and 2026–27 with approved `EN6156` engineering rows. The main shell is JavaScript-driven, so collection also used the official annual public reports. Other programmes, earlier and future cycles, and quota-specific amounts remain open.

## Extraction QA and discrepancies

- Compared the rendered official 2026–27 CAP Round I All India page 96 with extracted table 1, row 4. It preserved MMCOE Computer Engineering choice code `0615624510` and the original merit field `11453 (90.1234675)`. This is a historical cutoff, with the official merit/exam labels preserved separately. Maharashtra-seat cutoff files are distinct.
- The public CET 2026–27 summary confirms `06156` and published 240 regular CE seats and 12 TFWS seats. The Master Context's earlier college-page figure of 180 is a conflicting historical lead and must stay separate from annual CET authority. The 2026–27 seat matrix is not live vacancy evidence.
- The FRA source confirms approved 2026–27 amounts of ₹117,826 tuition and ₹17,674 development (₹135,500 total), matching the preliminary figures. The separate 2025–26 row shows ₹105,217 tuition and ₹15,783 development (₹121,000 total). These are approvals for specific years and exclude unsupported accommodation costs.
- Sampled DTE legacy scheme table rows preserved the ₹8 lakh income band, 50% male row and the published hostel-allowance table. These are scheme-specific archived values. Their presence does not establish entitlement or the current deadline.
- `evidence-samples.json` contains 11 sampled row/page locations. A sample is narrower than comprehensive numerical QA. Dashed and blank cells, unknown dates, uncertain merges and original leading zeros are preserved for review. The manifest validation command verified 258 versioned artifact references with zero errors. Exact fetched-content duplicate groups were empty in the sampled inventory; sanitized HTML can converge to the same retained object.

Five unrelated CET brochures were identified during final scope review and moved to local quarantine outside the handover; the source inventory records those exclusions. The collector now filters those programme URLs before fetching.

Privacy controls ignore raw archives, extracts, manifests, reports and run logs in Git. An offline hardening pass replaced 132 early HTML snapshots with sanitized equivalents, removing their superseded unsanitized copies. Unreadable documents and candidate-like records were held rather than persisted as source evidence. The candidate-code pattern scan of previously collected extracts found no matches, which is a limited screen rather than a full privacy audit.

## Knowledge domain and category coverage

Keyword screens attach candidate evidence to all 15 domain and 47 category assessments. A hit is reported as partial when the full requirement is still unverified. For artifact identifiers and source/page links see local `data/reports/coverage.json` and `coverage.md`.

| ID | Domain | Category assessments |
| --- | --- | --- |
| KD-01 | Institutional information | PARTIALLY_COVERED: 2 |
| KD-02 | Courses and branch guidance | PARTIALLY_COVERED: 2 |
| KD-03 | Eligibility and entrance examinations | PARTIALLY_COVERED: 2 |
| KD-04 | Cutoffs and admission chances | PARTIALLY_COVERED: 1 |
| KD-05 | Admission procedures and quotas | PARTIALLY_COVERED: 6 |
| KD-06 | Documents and deadlines | PARTIALLY_COVERED: 3 |
| KD-07 | Fees and financial assistance | PARTIALLY_COVERED: 3 |
| KD-08 | Academics and faculty | PARTIALLY_COVERED: 2, MISSING: 2 |
| KD-09 | Placements and internships | MISSING: 2, PARTIALLY_COVERED: 1 |
| KD-10 | Infrastructure and accommodation | PARTIALLY_COVERED: 5 |
| KD-11 | Campus life and student welfare | PARTIALLY_COVERED: 3, MISSING: 2, BLOCKED: 1 |
| KD-12 | Research and entrepreneurship | PARTIALLY_COVERED: 2 |
| KD-13 | International opportunities | PARTIALLY_COVERED: 1 |
| KD-14 | Location and official assistance | PARTIALLY_COVERED: 2, MISSING: 2 |
| KD-15 | Personalised admission guidance | MISSING: 1, PARTIALLY_COVERED: 2 |

| ID | Original category | Domain | Status | Candidate resources | Follow-up |
| --- | --- | --- | --- | ---: | --- |
| Q01 | General college information | KD-01 | PARTIALLY_COVERED | 10 | Verify full scope and current applicability for General college information. |
| Q02 | Accreditation, ranking and recognition | KD-01 | PARTIALLY_COVERED | 5 | Verify full scope and current applicability for Accreditation, ranking and recognition. |
| Q03 | Courses and programmes | KD-02 | PARTIALLY_COVERED | 36 | Verify full scope and current applicability for Courses and programmes. |
| Q04 | Admission eligibility | KD-03 | PARTIALLY_COVERED | 13 | Verify full scope and current applicability for Admission eligibility. |
| Q05 | Entrance exams and merit | KD-03 | PARTIALLY_COVERED | 18 | Verify full scope and current applicability for Entrance exams and merit. |
| Q06 | Cutoffs and admission chances | KD-04 | PARTIALLY_COVERED | 15 | Complete like-for-like round, route and category cutoffs across 2023–24 to 2027–28. |
| Q07 | CAP admission process | KD-05 | PARTIALLY_COVERED | 6 | Verify full scope and current applicability for CAP admission process. |
| Q08 | Institutional quota and ACAP | KD-05 | PARTIALLY_COVERED | 8 | Verify full scope and current applicability for Institutional quota and ACAP. |
| Q09 | Reservation and special categories | KD-05 | PARTIALLY_COVERED | 1 | Verify full scope and current applicability for Reservation and special categories. |
| Q10 | Direct second-year engineering | KD-05 | PARTIALLY_COVERED | 14 | MMCOE direct second-year intake, vacancies and round records. |
| Q11 | Postgraduate and doctoral admissions | KD-05 | PARTIALLY_COVERED | 17 | Verify full scope and current applicability for Postgraduate and doctoral admissions. |
| Q12 | Admission documents | KD-06 | PARTIALLY_COVERED | 8 | Verify full scope and current applicability for Admission documents. |
| Q13 | Application and reporting | KD-06 | PARTIALLY_COVERED | 4 | Verify full scope and current applicability for Application and reporting. |
| Q14 | Admission dates and deadlines | KD-06 | PARTIALLY_COVERED | 9 | Official final 2027–28 CAP schedule and subsequent amendments. |
| Q15 | Fees and education expenses | KD-07 | PARTIALLY_COVERED | 59 | Current FRA fee decisions for each programme and quota, plus separate hostel/mess charges. |
| Q16 | Fee payment, cancellation and refunds | KD-07 | PARTIALLY_COVERED | 1 | Verify full scope and current applicability for Fee payment, cancellation and refunds. |
| Q17 | Scholarships and financial assistance | KD-07 | PARTIALLY_COVERED | 57 | Current MahaDBT successor rules, amendments and deadlines for applicable schemes. |
| Q18 | Branch selection and career guidance | KD-02 | PARTIALLY_COVERED | 12 | Verify full scope and current applicability for Branch selection and career guidance. |
| Q19 | Academic structure and curriculum | KD-08 | PARTIALLY_COVERED | 13 | Verify full scope and current applicability for Academic structure and curriculum. |
| Q20 | Teaching methodology and faculty | KD-08 | MISSING | 0 | Verify full scope and current applicability for Teaching methodology and faculty. |
| Q21 | Workload and examination system | KD-08 | MISSING | 0 | Verify full scope and current applicability for Workload and examination system. |
| Q22 | Placement statistics and career outcomes | KD-09 | MISSING | 0 | Comparable, current aggregate placement denominators and median definitions. |
| Q23 | Placement training and professional development | KD-09 | MISSING | 0 | Verify full scope and current applicability for Placement training and professional development. |
| Q24 | Internships and industry exposure | KD-09 | PARTIALLY_COVERED | 16 | Verify full scope and current applicability for Internships and industry exposure. |
| Q25 | Campus infrastructure | KD-10 | PARTIALLY_COVERED | 8 | Verify full scope and current applicability for Campus infrastructure. |
| Q26 | Technology and computing facilities | KD-10 | PARTIALLY_COVERED | 8 | Verify full scope and current applicability for Technology and computing facilities. |
| Q27 | Library and learning resources | KD-10 | PARTIALLY_COVERED | 1 | Verify full scope and current applicability for Library and learning resources. |
| Q28 | Hostel and accommodation | KD-10 | PARTIALLY_COVERED | 1 | Current annual hostel charges, vacancies and allocation policy. |
| Q29 | Mess, canteen and food | KD-10 | PARTIALLY_COVERED | 2 | Current mess charges, inclusions and schedule. |
| Q30 | Location, transportation and connectivity | KD-14 | PARTIALLY_COVERED | 21 | Verify full scope and current applicability for Location, transportation and connectivity. |
| Q31 | Clubs and student organisations | KD-11 | PARTIALLY_COVERED | 2 | Verify full scope and current applicability for Clubs and student organisations. |
| Q32 | Sports, culture and campus life | KD-11 | MISSING | 0 | Verify full scope and current applicability for Sports, culture and campus life. |
| Q33 | Hackathons and competitions | KD-11 | PARTIALLY_COVERED | 8 | Verify full scope and current applicability for Hackathons and competitions. |
| Q34 | Research and development | KD-12 | PARTIALLY_COVERED | 1 | Verify full scope and current applicability for Research and development. |
| Q35 | Startup and entrepreneurship | KD-12 | PARTIALLY_COVERED | 6 | Verify full scope and current applicability for Startup and entrepreneurship. |
| Q36 | International opportunities and higher study | KD-13 | PARTIALLY_COVERED | 2 | Verify full scope and current applicability for International opportunities and higher study. |
| Q37 | Safety, discipline and wellbeing | KD-11 | BLOCKED | 0 | Verify full scope and current applicability for Safety, discipline and wellbeing. |
| Q38 | Accessibility and inclusive education | KD-11 | MISSING | 0 | Verify full scope and current applicability for Accessibility and inclusive education. |
| Q39 | First-year transition and onboarding | KD-08 | PARTIALLY_COVERED | 2 | Verify full scope and current applicability for First-year transition and onboarding. |
| Q40 | Alumni network and success stories | KD-11 | PARTIALLY_COVERED | 7 | Verify full scope and current applicability for Alumni network and success stories. |
| Q41 | Parent-specific enquiries | KD-15 | MISSING | 0 | Verify full scope and current applicability for Parent-specific enquiries. |
| Q42 | College comparison and decision-making | KD-15 | PARTIALLY_COVERED | 12 | Verify full scope and current applicability for College comparison and decision-making. |
| Q43 | Campus visits and counselling | KD-14 | MISSING | 0 | Current campus visit booking and office hours. |
| Q44 | Official contacts and assistance | KD-14 | MISSING | 0 | Verify full scope and current applicability for Official contacts and assistance. |
| Q45 | Official documents and useful links | KD-14 | PARTIALLY_COVERED | 12 | Verify full scope and current applicability for Official documents and useful links. |
| Q46 | Live admission information | KD-05 | PARTIALLY_COVERED | 6 | Current timestamped official vacancy notice for the applicable round. |
| Q47 | Personalised multi-constraint guidance | KD-15 | PARTIALLY_COVERED | 20 | Same-cycle eligibility, cutoff, approved fee and verified financial-assistance inputs. |

## Acceptance criteria

Direct tests: 21 ingestion tests and 8 existing backend tests passed. The database-dependent Phase 0 test was deselected. The three frontend regression tests passed. Ruff linting and formatting checks passed, as did pip dependency consistency. Phase 1 CI has a deterministic ingestion job and needs a pushed commit for a remote run.

| ID | Requirement | Status | Evidence and limitation |
| --- | --- | --- | --- |
| P1-01 | Correct MMCOE-Vector repository verified | PASS | Verified fetch/push origin and matched remote HEAD. |
| P1-02 | Starting branch, commit and working tree recorded | PASS | Clean master at c224ff0 before changes. |
| P1-03 | Existing Phase 0 implementation preserved | PASS | Diff preserves API, Docker and frontend runtime. |
| P1-04 | Relevant Phase 0 regression checks completed | PASS | 8 backend API and 3 frontend tests passed. |
| P1-05 | All five approved source families configured | PASS | Phase 0 registry plus five collection profiles. |
| P1-06 | Official linked-resource scope verified and documented | PASS | Exact hosts/paths and official referring URLs recorded. |
| P1-07 | Unauthorised source domains rejected | PASS | Deterministic scope and redirect tests. |
| P1-08 | Functional source discovery pipeline implemented | PASS | Live sitemap/navigation discovery with persisted frontier. |
| P1-09 | Functional webpage collection implemented | PASS | Live HTML collection in all five families. |
| P1-10 | Relevant JavaScript-rendered resources supported or limitations documented | PASS | Sparse shells marked partial; no browser requests used to bypass controls. |
| P1-11 | Functional PDF and document extraction implemented | PASS | Live PDFs plus synthetic PDF/CSV/XLSX test coverage. |
| P1-12 | Functional relevant table extraction implemented | PASS | Live cap and fee rows plus test cell fidelity. |
| P1-13 | MMCOE live collection executed | PASS | Live institutional artifact counts in source summary. |
| P1-14 | CET Cell live collection executed | PASS | Live CET artifacts in source summary. |
| P1-15 | NTA JEE Main live collection executed | PASS | Live NTA artifacts in source summary. |
| P1-16 | MahaDBT live collection executed | PASS | Live scheme artifacts in source summary. |
| P1-17 | FRA live collection executed | PASS | Two annual public engineering fee reports and portal shells. |
| P1-18 | Relevant MMCOE institutional information collected | PASS | Admission pages, programmes and institutional support evidence retained. |
| P1-19 | Relevant engineering admission regulations collected | PASS | 2026–27 technical admissions brochure extracted; two pages were held from extraction. |
| P1-20 | Available MMCOE historical cutoff records collected | BLOCKED | 2026–27 and some 2024–25 cutoff evidence retained; older/full round history remains incomplete. |
| P1-21 | Available intake, choice-code and seat-matrix records collected | FAIL | Annual institute summaries and 2026–27 seat-matrix pages retained; full multi-route coverage remains open. |
| P1-22 | Relevant JEE Main official information collected | PASS | JEE Main 2027 bulletin, syllabus and FAQ extracted. |
| P1-23 | Relevant scholarship information collected | PASS | Legacy public DTE and welfare schemes retained; successor and cycle applicability require review. |
| P1-24 | Available official MMCOE fee records collected | FAIL | 2025–26 and 2026–27 EN6156 engineering decisions verified; remaining priority cycles and programmes need evidence. |
| P1-25 | Academic-year metadata preserved where available | PASS | Explicit year spans preserved; unknown years remain null and exam years are separate. |
| P1-26 | Source provenance maintained for extracted artifacts | PASS | URL, referrer, source, hashes and retained path checked. |
| P1-27 | Document and table evidence locations preserved where applicable | PASS | Original page numbers, worksheet names and numbered table rows retained. |
| P1-28 | Structured raw records generated without invented values | PASS | Raw tabular rows and original cells preserved; no facts synthesized. |
| P1-29 | Duplicate detection and content integrity checks implemented | PASS | SHA-256 body/stored hashes and content-addressed objects; retry/resume checks. |
| P1-30 | Resumable collection functionality verified | PASS | Live retries/resumes reused existing contents and a deterministic hash checkpoint passed. |
| P1-31 | Bounded retries and responsible rate limits implemented | PASS | Sequential per-source access, bounded throttling/retries/size and robots handling. |
| P1-32 | Collection failures recorded accurately | PASS | Latest failed/restricted attempts and reasons persisted. |
| P1-33 | Privacy exclusions implemented and verified | PASS | URL filters, exclusion tests, sanitized snapshots, and candidate-code pattern scan. |
| P1-34 | Appropriate public-repository data retention controls established | PASS | Git ignore checks covered raw, extracted, manifests, reports and logs. |
| P1-35 | Complete source inventory generated | FAIL | Inventory contains all observed outcomes; full relevant frontier has pending URLs. |
| P1-36 | All 15 knowledge domains assessed | PASS | All 15 canonical domains assessed with linkage to query categories. |
| P1-37 | All 47 query categories assessed | PASS | All 47 categories assessed with candidate evidence and gaps. |
| P1-38 | Missing-information register completed | PASS | Local gap register records all category-level checks and priority gaps. |
| P1-39 | Source discrepancy register completed | PASS | Preliminary-versus-source evidence and applicability differences documented. |
| P1-40 | Automated ingestion and extraction tests executed | PASS | 21 ingestion tests passed; backend and frontend regression passed. |
| P1-41 | Representative live extraction quality checks completed | PASS | CAP page 96 visually compared; FRA rows cross-checked with official response; sample set logged. |
| P1-42 | Collection and extraction commands verified | PASS | Executed smoke, discovery, collect, retry, resume, offline extraction, validation and reporting commands. |
| P1-43 | Source-specific coverage reports generated | PASS | Five source summaries and detailed links in local reports. |
| P1-44 | Collection architecture and execution documentation completed | PASS | Collection guide and source scopes documented. |
| P1-45 | Phase 1 implementation report completed | PASS | This report records actual artifacts, checks and limitations. |
| P1-46 | Collected local data retained and Phase 2 handover documented | PASS | Corpus remains in the existing checkout; handover paths documented. |
| P1-47 | Phase 1 changes reviewed and appropriately committed | PASS | Phase 1 code and documentation reviewed and locally committed; remote sync tracked at handoff. |
| P1-48 | No Phase 2 or subsequent development work initiated | PASS | Phase 0 application retained. Scope limited to Phase 1. |

## Handover and unresolved work

The local `data/raw/objects`, `data/extracted`, `data/manifests`, and `data/reports` directories contain the handover evidence. The reports include source coverage, complete observed resource inventory, failed reasons, academic-year metadata, duplicate references, missing information, discrepancy review and sampled records. `data/logs` retains the run summaries. Store backups privately as described in [the execution guide](../specifications/collection.md).

Remaining work includes triaging the unattempted relevant MMCOE frontier, older and route-specific CAP cutoff/seat records, an approved review route for scanned material, full FRA cycle/programme coverage, and confirming that legacy scholarship and hostel evidence applies to the target cycle. For the 2023–24 outage, an officially published aggregate copy or restored portal access is needed. For scans, obtain a permitted text version or reviewed offline OCR with privacy screening. Final 2027–28 facts must be verified from applicable official publications. Begin no subsequent development from this incomplete collection without owner authorisation.

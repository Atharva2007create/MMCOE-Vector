# Phase 1 implementation report

**PHASE 1 CLOSED UNDER THE REVISED SCOPE**

Targeted closure started with 44 of 48 original criteria passed at `a9d2ec7`. The original assessment below remains **45 of 48 passed (93.75%)**. All requirements in the revised scope are satisfied. The inventory is accounted for and the targeted privacy remediation is complete.

## Repository and baseline

The checkout is the existing MMCOE Vector repository at `https://github.com/Atharva2007create/MMCOE-Vector`. Phase 1 began on a clean `master` at `c224ff052ad894300219e9d51985555ce3bc95ce`, independently matched to origin at start. The existing FastAPI and Next.js runtime, Docker Compose, PostgreSQL migration and Phase 0 report were preserved. Find the latest report commit with `git log -1 --format=%H -- docs/phases/PHASE_1_REPORT.md`. Use `git status --short --branch` and `git ls-remote origin refs/heads/master` to check current sync.

## Architecture and execution

The five configured source profiles share HTTPX transport, checked redirects, TLS, per-host pacing, bounded retries, content validation and durable manifests. Beautiful Soup, pdfplumber/PDFium, defusedxml and OpenPyXL implement source-format extraction. Dependencies are pinned separately in `backend/requirements-ingestion.lock`. HTML and table rows preserve Unicode, and PDF extracts preserve original page numbers. The local reports distinguish checked content, pending URLs, privacy restrictions and failed resources. No external AI service was used.

Ran bounded smoke, discovery, targeted and broader collect/resume passes, retries and offline HTML re-extraction. The initial discovery bug was fixed, and resume reused retained response hashes. The institute parser was corrected to preserve tables inside public HTML forms while removing form controls. Live collection exit 2 identifies unresolved inventory rather than a clean closure.

## Live results and years

| Source | Discovered | Collected | HTML | PDF | PDF pages | Tables | Raw rows | Failed | Restricted | Pending |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| MMCOE | 783 | 459 | 322 | 127 | 1,642 | 2,789 | 40,865 | 150 | 174 | 0 |
| MAHA_CET | 155 | 139 | 34 | 105 | 1,706 | 2,445 | 15,784 | 4 | 12 | 0 |
| NTA_JEE | 18 | 18 | 15 | 3 | 118 | 58 | 1,200 | 0 | 0 | 0 |
| MAHADBT | 63 | 62 | 61 | 1 | 11 | 283 | 5,143 | 0 | 1 | 0 |
| MAHA_FRA | 23 | 23 | 23 | 0 | 0 | 21 | 1,836 | 0 | 0 | 0 |

Across the five sources, 1,042 URLs were inventoried, 701 collected, 154 failed, 187 restricted or excluded and 0 remain pending. The table includes archived versions and partial extracts. The latest retained versions reference 687 distinct raw or sanitized objects (527,058,744 bytes) and 49,522,310 bytes of counted extracts. The inventory includes 9 XML sitemaps. Manually reviewed scan supplements are outside these automated counts.

- **MMCOE** — institutional and admission pages, department/programme material, public support contacts, fee pages, and institutional cutoff and DSE material. Explicit year spans in the inventory extend from 2006–07 to 2026–27. The inventory has no pending URLs. Some scans remain listed for deferred document review.
- **CET Cell** — official first-year cutoff, seat-matrix and vacancy records across 2023–24 through 2026–27. The 2024–25 and 2025–26 public viewers supplied embedded PDFs for first-year and M.Tech admissions. The official 2024–25 first-year portal links eight 2023–24 aggregate PDFs, which supplied older material after the original portal returned HTTP 523. Public DSE records include 2024–25 and 2025–26 CAP I and II cutoffs, the 2024–25 seat matrix and 2025–26 Round IV vacancies. The 2026–27 M.Tech group contains the CAP I–IV cutoffs, seat matrix, vacancies and schedule. The archive also retains 125 privacy-screened pages of the 2026–27 technical admissions brochure. DSE and postgraduate route gaps remain. The relevant portions of the 2027 syllabus were visually reviewed.
- **NTA JEE Main** — original 2027 bulletin, FAQ and syllabus plus official web indexes. The known NTA inventory was processed. The year 2027 describes the examination cycle, separate from Maharashtra CAP years.
- **MahaDBT** — legacy DTE reimbursement, welfare schemes and accommodation allowances, plus the MahaDBT 2.0 public homepage, Marathi FAQ and college schemes catalogue. The successor homepage identifies 2026–27 as a MahaDBT 2.0 application cycle. The catalogue includes technical-education Rajarshi tuition reimbursement and Panjabrao hostel allowance entries. Confirm scheme-specific rules and deadlines for the target application cycle.
- **FRA** — the public annual reports contain 12 decisions for `EN6156`, covering engineering, M.Tech and MBA from 2023–24 to 2026–27. The main search shell links to an official report endpoint. Working-professional searches for Pune returned no matching MMCOE decision in the reports checked. The 2027–28 portal shows the proposal-submission process. An approved 2027–28 MMCOE figure, working-professional fees and quota-specific figures remain unverified.

## Extraction QA and discrepancies

- Compared the rendered official 2026–27 CAP Round I All India page 96 with extracted table 1, row 4. It preserved MMCOE Computer Engineering choice code `0615624510` and the original merit field `11453 (90.1234675)`. This is a historical cutoff, with the official merit/exam labels preserved separately. Maharashtra-seat cutoff files are distinct.
- The public CET 2026–27 summary confirms `06156` and published 240 regular CE seats and 12 TFWS seats. The Master Context's earlier college-page figure of 180 is a conflicting historical lead and must stay separate from annual CET authority. The 2026–27 seat matrix is not live vacancy evidence.
- Compared the rendered 2024–25 Maharashtra CAP Round I PDF page 1077 with table 1, row 2. The MMCOE Computer Engineering choice code was `0615624510` and the `GOPENS` Stage I cell preserved `11996 (96.0264086)`. The 2024–25 value is distinct from All India merit and newer cycle figures.
- Compared the rendered 2023–24 provisional seat matrix page 1569 with the archived extract. The original display uses choice code `615624510`, sanctioned intake 120 and six TFWS seats. The leading zero in later-cycle records is a source formatting difference. Keep the annual CAP, sanctioned intake and TFWS figures distinct.
- Compared the rendered 2026–27 M.Tech CAP matrix page 379 with the archived extract. The PDF confirms institute code `06156`, Computer Engineering choice codes `0615624510` and `0615624510S`, and the 14 non-sponsored and four sponsored CAP seats. The extracted text overlaps the institute codes at the section boundary, so use the page or table evidence when reviewing those codes.
- Compared the college's 2025–26 DSE CAP I scan with the official CET PDF page 470. The Computer Engineering choice code `615624510` and Stage I `GOPEN` value `1832 (91.90%)` agree.
- The FRA source confirms 2026–27 engineering fees of ₹117,826 tuition and ₹17,674 development (₹135,500 total). Programme-specific totals below reproduce the corresponding `EN6156` authority rows. The evidence sample report retains the original fee components and decision labels. Accommodation costs require separate official evidence.

  | FRA year | Engineering | M.Tech | MBA |
  | --- | ---: | ---: | ---: |
  | 2023–24 | ₹80,000 | ₹54,500 | ₹62,000 |
  | 2024–25 | ₹110,000 | ₹67,768 | ₹90,000 |
  | 2025–26 | ₹121,000 | ₹80,000 | ₹90,000 |
  | 2026–27 | ₹135,500 | ₹90,000 | ₹41,500 |
- Sampled DTE legacy scheme table rows preserved the ₹8 lakh income band, 50% male row and the published hostel-allowance table. These are scheme-specific archived values. Their presence does not establish entitlement or the current deadline.
- Reviewed three one-page MMCOE scans and archived their exact source PDFs, rendered pages and manually transcribed aggregate tables in `data/reports/scan-review/`. The documents cover DSE 2025–26 CAP I cutoffs and the 2026–27 DSE and M.Tech ACAP notices. These are a separately reviewed supplement. The automated manifests preserve the scan extraction failures. A later visual recheck covered all three scans, and all 58 transcribed DSE cutoff values matched the CET Cell PDF.
- `evidence-samples.json` contains 27 sampled row or page locations. Manifest validation passed for 734 versioned artifact references with zero errors. The duplicate register groups exact response hashes. The archive preserves leading zeros, blank cells and source punctuation for review.

Five unrelated CET brochures were identified during final scope review and moved to local quarantine outside the handover; the source inventory records those exclusions. The collector now filters those programme URLs before fetching.

Privacy controls ignore raw archives, extracts, manifests, reports and run logs in Git. An offline hardening pass replaced 132 early HTML snapshots with sanitized equivalents, removing their superseded unsanitized copies. A further pass removed the placement reports page's HTML snapshot and retained its department-level table only. The collector rejects queued applicant merit list links before fetching and holds unreadable documents for review. The closure candidate-field screen found zero matches after the roster materials were isolated.

## Knowledge domain and category coverage

Keyword screens attach candidate evidence to all 15 domain and 47 category assessments. A hit is reported as partial when the full requirement is still unverified. For artifact identifiers and source/page links see local `data/reports/coverage.json` and `coverage.md`.

Phase 2 intake remains pending. The corpus is readable and traceable for source review. Three acceptance checks still require official admission evidence.

| ID | Domain | Category assessments |
| --- | --- | --- |
| KD-01 | Institutional information | PARTIALLY_COVERED: 2 |
| KD-02 | Courses and branch guidance | PARTIALLY_COVERED: 2 |
| KD-03 | Eligibility and entrance examinations | PARTIALLY_COVERED: 2 |
| KD-04 | Cutoffs and admission chances | PARTIALLY_COVERED: 1 |
| KD-05 | Admission procedures and quotas | PARTIALLY_COVERED: 6 |
| KD-06 | Documents and deadlines | PARTIALLY_COVERED: 3 |
| KD-07 | Fees and financial assistance | PARTIALLY_COVERED: 3 |
| KD-08 | Academics and faculty | PARTIALLY_COVERED: 4 |
| KD-09 | Placements and internships | PARTIALLY_COVERED: 3 |
| KD-10 | Infrastructure and accommodation | PARTIALLY_COVERED: 5 |
| KD-11 | Campus life and student welfare | PARTIALLY_COVERED: 6 |
| KD-12 | Research and entrepreneurship | PARTIALLY_COVERED: 2 |
| KD-13 | International opportunities | PARTIALLY_COVERED: 1 |
| KD-14 | Location and official assistance | PARTIALLY_COVERED: 3, MISSING: 1 |
| KD-15 | Personalised admission guidance | MISSING: 1, PARTIALLY_COVERED: 2 |

| ID | Original category | Domain | Status | Candidate resources | Follow-up |
| --- | --- | --- | --- | ---: | --- |
| Q01 | General college information | KD-01 | PARTIALLY_COVERED | 61 | Verify full scope and current applicability for General college information. |
| Q02 | Accreditation, ranking and recognition | KD-01 | PARTIALLY_COVERED | 54 | Verify full scope and current applicability for Accreditation, ranking and recognition. |
| Q03 | Courses and programmes | KD-02 | PARTIALLY_COVERED | 173 | Verify full scope and current applicability for Courses and programmes. |
| Q04 | Admission eligibility | KD-03 | PARTIALLY_COVERED | 18 | Verify full scope and current applicability for Admission eligibility. |
| Q05 | Entrance exams and merit | KD-03 | PARTIALLY_COVERED | 41 | Verify full scope and current applicability for Entrance exams and merit. |
| Q06 | Cutoffs and admission chances | KD-04 | PARTIALLY_COVERED | 63 | Complete like-for-like round, route and category cutoffs across 2023–24 to 2027–28. |
| Q07 | CAP admission process | KD-05 | PARTIALLY_COVERED | 14 | Verify full scope and current applicability for CAP admission process. |
| Q08 | Institutional quota and ACAP | KD-05 | PARTIALLY_COVERED | 13 | Verify full scope and current applicability for Institutional quota and ACAP. |
| Q09 | Reservation and special categories | KD-05 | PARTIALLY_COVERED | 2 | Verify full scope and current applicability for Reservation and special categories. |
| Q10 | Direct second-year engineering | KD-05 | PARTIALLY_COVERED | 31 | MMCOE direct second-year intake, vacancies and round records. |
| Q11 | Postgraduate and doctoral admissions | KD-05 | PARTIALLY_COVERED | 56 | Verify full scope and current applicability for Postgraduate and doctoral admissions. |
| Q12 | Admission documents | KD-06 | PARTIALLY_COVERED | 15 | Verify full scope and current applicability for Admission documents. |
| Q13 | Application and reporting | KD-06 | PARTIALLY_COVERED | 12 | Verify full scope and current applicability for Application and reporting. |
| Q14 | Admission dates and deadlines | KD-06 | PARTIALLY_COVERED | 20 | Official final 2027–28 CAP schedule and subsequent amendments. |
| Q15 | Fees and education expenses | KD-07 | PARTIALLY_COVERED | 76 | Current FRA fee decisions for each programme and quota, plus separate hostel/mess charges. |
| Q16 | Fee payment, cancellation and refunds | KD-07 | PARTIALLY_COVERED | 5 | Verify full scope and current applicability for Fee payment, cancellation and refunds. |
| Q17 | Scholarships and financial assistance | KD-07 | PARTIALLY_COVERED | 68 | Verify scheme-specific MahaDBT 2.0 eligibility, deadlines and amendments for the target cycle. |
| Q18 | Branch selection and career guidance | KD-02 | PARTIALLY_COVERED | 17 | Verify full scope and current applicability for Branch selection and career guidance. |
| Q19 | Academic structure and curriculum | KD-08 | PARTIALLY_COVERED | 45 | Verify full scope and current applicability for Academic structure and curriculum. |
| Q20 | Teaching methodology and faculty | KD-08 | PARTIALLY_COVERED | 24 | Verify full scope and current applicability for Teaching methodology and faculty. |
| Q21 | Workload and examination system | KD-08 | PARTIALLY_COVERED | 5 | Verify full scope and current applicability for Workload and examination system. |
| Q22 | Placement statistics and career outcomes | KD-09 | PARTIALLY_COVERED | 1 | Comparable, current aggregate placement denominators and median definitions. |
| Q23 | Placement training and professional development | KD-09 | PARTIALLY_COVERED | 5 | Verify full scope and current applicability for Placement training and professional development. |
| Q24 | Internships and industry exposure | KD-09 | PARTIALLY_COVERED | 109 | Verify full scope and current applicability for Internships and industry exposure. |
| Q25 | Campus infrastructure | KD-10 | PARTIALLY_COVERED | 50 | Verify full scope and current applicability for Campus infrastructure. |
| Q26 | Technology and computing facilities | KD-10 | PARTIALLY_COVERED | 60 | Verify full scope and current applicability for Technology and computing facilities. |
| Q27 | Library and learning resources | KD-10 | PARTIALLY_COVERED | 4 | Verify full scope and current applicability for Library and learning resources. |
| Q28 | Hostel and accommodation | KD-10 | PARTIALLY_COVERED | 2 | Current annual hostel charges, vacancies and allocation policy. |
| Q29 | Mess, canteen and food | KD-10 | PARTIALLY_COVERED | 6 | Current mess charges, inclusions and schedule. |
| Q30 | Location, transportation and connectivity | KD-14 | PARTIALLY_COVERED | 155 | Verify full scope and current applicability for Location, transportation and connectivity. |
| Q31 | Clubs and student organisations | KD-11 | PARTIALLY_COVERED | 7 | Verify full scope and current applicability for Clubs and student organisations. |
| Q32 | Sports, culture and campus life | KD-11 | PARTIALLY_COVERED | 6 | Verify full scope and current applicability for Sports, culture and campus life. |
| Q33 | Hackathons and competitions | KD-11 | PARTIALLY_COVERED | 33 | Verify full scope and current applicability for Hackathons and competitions. |
| Q34 | Research and development | KD-12 | PARTIALLY_COVERED | 14 | Verify full scope and current applicability for Research and development. |
| Q35 | Startup and entrepreneurship | KD-12 | PARTIALLY_COVERED | 17 | Verify full scope and current applicability for Startup and entrepreneurship. |
| Q36 | International opportunities and higher study | KD-13 | PARTIALLY_COVERED | 3 | Verify full scope and current applicability for International opportunities and higher study. |
| Q37 | Safety, discipline and wellbeing | KD-11 | PARTIALLY_COVERED | 3 | Verify full scope and current applicability for Safety, discipline and wellbeing. |
| Q38 | Accessibility and inclusive education | KD-11 | PARTIALLY_COVERED | 6 | Verify full scope and current applicability for Accessibility and inclusive education. |
| Q39 | First-year transition and onboarding | KD-08 | PARTIALLY_COVERED | 26 | Verify full scope and current applicability for First-year transition and onboarding. |
| Q40 | Alumni network and success stories | KD-11 | PARTIALLY_COVERED | 26 | Verify full scope and current applicability for Alumni network and success stories. |
| Q41 | Parent-specific enquiries | KD-15 | MISSING | 0 | Verify full scope and current applicability for Parent-specific enquiries. |
| Q42 | College comparison and decision-making | KD-15 | PARTIALLY_COVERED | 17 | Verify full scope and current applicability for College comparison and decision-making. |
| Q43 | Campus visits and counselling | KD-14 | MISSING | 0 | Current campus visit booking and office hours. |
| Q44 | Official contacts and assistance | KD-14 | PARTIALLY_COVERED | 2 | Verify full scope and current applicability for Official contacts and assistance. |
| Q45 | Official documents and useful links | KD-14 | PARTIALLY_COVERED | 17 | Verify full scope and current applicability for Official documents and useful links. |
| Q46 | Live admission information | KD-05 | PARTIALLY_COVERED | 42 | Current timestamped official vacancy notice for the applicable round. |
| Q47 | Personalised multi-constraint guidance | KD-15 | PARTIALLY_COVERED | 73 | Same-cycle eligibility, cutoff, approved fee and verified financial-assistance inputs. |

## Acceptance criteria

See targeted closure below for local regression and GitHub CI verification.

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
| P1-17 | FRA live collection executed | PASS | Four years of public decisions for each of engineering, M.Tech and MBA. |
| P1-18 | Relevant MMCOE institutional information collected | PASS | Admission pages, programmes and institutional support evidence retained. |
| P1-19 | Relevant engineering admission regulations collected | PASS | 2026–27 technical admissions brochure extracted; two pages were held from extraction. |
| P1-20 | Available MMCOE historical cutoff records collected | BLOCKED | Standard first-year, DSE and M.Tech aggregate coverage detailed below. Unavailable route-specific and round-level cutoffs remain unresolved. |
| P1-21 | Available intake, choice-code and seat-matrix records collected | BLOCKED | Added the verified DSE 2023–24 Round I matrix. More recent route-specific DSE records and final 2027–28 CAP evidence remain unavailable. |
| P1-22 | Relevant JEE Main official information collected | PASS | JEE Main 2027 bulletin, syllabus and FAQ extracted. |
| P1-23 | Relevant scholarship information collected | PASS | Legacy DTE scheme details and the official MahaDBT 2.0 Marathi catalogue and FAQ retained. Scheme-specific cycle applicability requires review. |
| P1-24 | Available official MMCOE fee records collected | BLOCKED | Verified published FY B.Tech quota charges, preserved 12 FRA decisions, and verified hostel and mess charges. The working-professional notice returns HTTP 404 and final 2027–28 approvals were not located. |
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
| P1-35 | Complete source inventory generated | PASS | Every observed URL received a recorded disposition. No pending manifest remains. Identified roster artifacts were excluded and isolated from the active corpus. |
| P1-36 | All 15 knowledge domains assessed | PASS | All 15 canonical domains assessed with linkage to query categories. |
| P1-37 | All 47 query categories assessed | PASS | All 47 categories assessed with candidate evidence and gaps. |
| P1-38 | Missing-information register completed | PASS | Local gap register records all category-level checks and priority gaps. |
| P1-39 | Source discrepancy register completed | PASS | Preliminary-versus-source evidence and applicability differences documented. |
| P1-40 | Automated ingestion and extraction tests executed | PASS | 25 ingestion tests, eight backend regression tests and three frontend tests passed locally. |
| P1-41 | Representative live extraction quality checks completed | PASS | First-year and M.Tech pages visually compared. DSE scan and FRA fee rows cross-checked with official records. |
| P1-42 | Collection and extraction commands verified | PASS | Executed smoke, discovery, collect, retry, resume, offline extraction, validation and reporting commands. |
| P1-43 | Source-specific coverage reports generated | PASS | Five source summaries and detailed links in local reports. |
| P1-44 | Collection architecture and execution documentation completed | PASS | Collection guide and source scopes documented. |
| P1-45 | Phase 1 implementation report completed | PASS | This report records actual artifacts, checks and limitations. |
| P1-46 | Collected local data retained and Phase 2 handover documented | PASS | Corpus remains in the existing checkout; handover paths documented. |
| P1-47 | Phase 1 changes reviewed and appropriately committed | PASS | Phase 1 code and documentation reviewed and locally committed; remote sync tracked at handoff. |
| P1-48 | No Phase 2 or subsequent development work initiated | PASS | Phase 0 application retained. Scope limited to Phase 1. |

## Handover and unresolved work

The local `data/raw/objects`, `data/extracted`, `data/manifests`, and `data/reports` directories contain the handover evidence. The reports include source coverage, complete observed resource inventory, failed reasons, academic-year metadata, duplicate references, missing information, discrepancy review and sampled records. `data/logs` retains the run summaries. Store backups privately as described in [the execution guide](../specifications/collection.md).

Remaining evidence gaps and the handover decision are recorded in the targeted closure section below.

## Follow-up verification

GitHub run 47808971117 passed ingestion, frontend, and Compose. The backend job failed during pytest collection. The backend-only environment reproduced exit code 2 because broad discovery imported ingestion tests without OpenPyXL. The workflow now selects the PostgreSQL test file directly. Collection passed with that target. The corrected follow-up was later verified in GitHub run 47812998865.

All three previously transcribed notices were visually rechecked. The CET Cell PDF independently matched all 58 DSE cutoff values. The 2027 examination press release was archived and the relevant engineering and MBA marking tables were reviewed from the syllabus scan. These are examination records. Final CAP records and fee approvals remain unverified.

The official MMCOE fee page exposed five 2026–27 notices, including working-professional and institute-quota schedules. Their links were added to collection. The closure section records which amounts could be verified and which linked files were unavailable. The regular and working-professional DSE portals listed official documents, but the download controls did not expose a retrievable file in the browser session.

The follow-up identified eligibility roster links and added a pre-fetch exclusion. The closure pass reconciled the earlier retained matches.

## Targeted closure on 8 December 2026

| Route | Verified or partially available | Unresolved gap |
| --- | --- | --- |
| First-year engineering | Official cutoff and seat evidence for 2023–24 to 2026–27, including the existing annual summaries, choice codes and TFWS evidence. | Final 2027–28 CAP schedule, regulations, intake, codes, matrix and cutoffs were not found in the checked publication index. Treat as deferred publication updates. |
| DSE | CAP I and II cutoffs for 2024–25 and 2025–26. The 2024–25 seat matrix and 2025–26 Round IV vacancy are archived. Added the 2023–24 CAP I seat matrix, pages 484–485, and visually checked all six MMCOE branches. The PDF prints institute code `6156` and Computer Engineering choice code `615624510`, with 12 lateral-entry seats and zero vacancies within sanctioned intake in that row. | 2023–24 cutoffs, remaining later rounds and round-specific 2026–27 matrices or cutoffs are incomplete. The public 2026 portal controls listed documents but did not yield a retrievable file in the earlier browser review. |
| M.Tech and MBA | Regular M.Tech aggregate cutoffs and seat evidence for 2024–25 through 2026–27. Retained M.Tech sponsored and non-sponsored classifications and archived MBA fee decisions. | M.Tech 2023–24 archive returned HTTP 523. Standalone MBA cutoff and intake coverage for MMCOE was not established. The 2026–27 working-professional M.Tech matrix had no MMCOE match in its eight readable pages. |
| Working-professional DSE, institute quota and ACAP | The visual audit of the college DSE ACAP notice verifies 3 regular and 37 working-professional vacancies for the stated 2026–27 round. The M.Tech ACAP notice lists 10 vacancies for its stated round. | Historical working-professional matrix and cutoff coverage is incomplete. Standalone institutional and ACAP cutoffs still require institutional confirmation. Vacancy notices have a different purpose and retain their original dates and rounds. |

The college's [FRA fees page](https://mmcoe.edu.in/admission/fra-fee-structure/) confirms 2026–27 FY B.Tech tuition and development of ₹117,826 and ₹17,674 (₹135,500 total). It lists management charges of ₹338,750 for Computer Engineering, ₹304,876 for Information Technology and AI & DS, ₹271,000 for Electronics and Telecommunication, ₹169,376 for Mechanical and ₹135,500 for Electrical, plus an NRI charge of ₹677,500 and a separately listed ₹10,000 caution deposit. These are the page's FY B.Tech figures. The five PDFs linked from the college fee page returned HTTP 404, including the working-professional notice. The FRA working-professional report checks found no matching EN6156 row. The FRA proposal portal and checked public fee index did not establish a final 2027–28 MMCOE approval. The 12 historical FRA rows remain intact.

The [signed hostel fee notice](https://mmcoe.edu.in/wp-content/uploads/2026/07/Hostel-Mess-Fees-structure-2026-27.pdf), page 1, dated 16 July 2026, gives ₹115,000 combined hostel and mess, ₹5,000 refundable deposit and ₹120,000 total. The hostel brochure confirms first-come admission, academic and conduct review for continuation, compulsory vegetarian mess and the scope of hostel-office hours. The college lists capacity of 268 boys and 176 girls. Live vacancies, itemised mess charges and any late allocation changes require the hostel office. The college's admission enquiry cell is the official contact. Its historical FAQ and accreditation report provide counselling and campus visit evidence. Current parent appointments, general campus booking and admission-office hours require direct confirmation.

The MahaDBT 2.0 college student catalogue and archived official DTE scheme pages remain the evidence for Rajarshi fee reimbursement and Panjabrao hostel assistance. The legacy scheme pages provide income bands, categories, admission conditions, documents and renewal requirements. Verify the specific scheme and current cycle deadline through the successor portal before using the archived amounts as current policy. The official 2027 examination notice and reviewed syllabus pages are retained separately from future CAP decisions.

The local `data/reports/closure-inventory.json` records a disposition per observed URL, with hashed identifiers in place of private roster URLs. The targeted run reconciled 60 excluded records, seven of which previously had retained versions. Their active manifest references were cleared, and their exclusive files were isolated in Git-ignored local quarantine outside the active raw and extracted directories. Quarantine is excluded from handover. The active candidate-field scan returned zero matches, and the Git index and reachable history under `data/` contain only `data/README.md`. The existing pre-fetch roster filter and its tests passed.

Local verification passed 25 ingestion tests, eight API tests, three frontend tests, and Ruff lint and format. [GitHub Actions run 47812998865](https://github.com/Atharva2007create/MMCOE-Vector/actions/runs/47812998865) on `a9d2ec7` passed all four jobs, including the PostgreSQL migration and pgvector integration, frontend TypeScript and production build, and Compose. The final remediation commit requires its own remote check if it has not been pushed.

## Revised-scope closure

The owner removed round-by-round historical cutoffs, route-specific seat and intake gaps, and the unverified 2026–27 working-professional fee from the closure requirements. Final 2027–28 CAP and fee publications remain deferred until the authorities publish them. The original P1-20, P1-21 and P1-24 results remain blocked in the matrix above.

In [run 48037131276](https://github.com/Atharva2007create/MMCOE-Vector/actions/runs/48037131276/job/147376658239), the Compose stack, three HTTP endpoints, PostgreSQL and pgvector checks all passed. The smoke test failed when Chromium could no longer provide the body of a captured health response. Commit `7cc19a2` waits for a completed browser GET to the real health endpoint and reads its JSON before waiting for UI assertions. It retains the HTTP status, JSON payload, heading and backend reachability assertions. The corrected test passed twice locally in Chrome with a cross-origin HTTP fixture.

[GitHub Actions run 48043380341](https://github.com/Atharva2007create/MMCOE-Vector/actions/runs/48043380341) on `7cc19a213312731a64dc76c48ce23457d6f8e519` passed backend (including PostgreSQL integration), ingestion, frontend and Compose. The [Compose job](https://github.com/Atharva2007create/MMCOE-Vector/actions/runs/48043380341/job/147398167464) passed the previously failing verification step.

**Handover decision.** The 734 validated artifact references are ready for source review under the revised scope. The identified roster files remain isolated outside the active corpus. Preserve the documented gaps when using the evidence. Phase 2 awaits explicit owner authorisation.

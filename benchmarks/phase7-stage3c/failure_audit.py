"""Reconstruct lost evidence from the exposed trial. English glosses and oracle never enter search code."""

from collections import Counter, defaultdict
from dataclasses import asdict

from app.chat.language import detect
from app.ingestion.__main__ import save
from app.knowledge.documentary_query import interpret_documentary_query
from app.knowledge.retrieval import SearchFilters, SearchRequest
from full_confirmation import Local
from local_archive import snapshot
from pilot import HERE, DirectSearch, connect, evaluate, supports
from scorecard import load

GLOSS = dict(
    line.split("|", 1)
    for line in """library-phone|Does the college central library permit the use of mobile phones?
hostel-solar|How does the hostel heat water?
mechanical-reading|What two types of resources are kept in the departmental library for mechanical engineering?
library-tools|Which software for detecting plagiarism is provided by the central library?
electrical-nep|How has NEP expanded the range of subjects according to the electrical engineering careers page?
library-founding|In which year was MMCOE's central library established?
guidance-individual|Does the career guidance club offer counselling tailored to individual goals?
mba-duration|How many minutes of actual test time does MAH MBA MMS CET 2026 provide?
mca-nationality|What is the citizenship requirement to take Maharashtra MCA CET 2026?
design-relaxation|What percentage concession is given to EWS candidates in the 2026 Maharashtra undergraduate design entrance exam?
nursing-penalty|Is there a penalty for a wrong answer in Maharashtra Nursing CET 2026?
engineering-centre|Where did Maharashtra BE BTech applicants have to take their documents for physical scrutiny in 2024-25?
engineering-refund|Could students get a refund of the application fee for first year engineering admission in Maharashtra in 2024-25?
mca-venue|How much time might a candidate have to spend at the examination venue in all for MAH MCA CET 2026?
jee-post|According to JEE Main 2027 FAQs are admit cards sent by post?
jee-login|Is the same application number valid for both sessions per the JEE Main 2027 bulletin?
jee-coordinate|Which unit covers coordinate geometry in JEE Main 2027 paper one?
jee-application|Where is the notice about changes to the application form for JEE Main 2026 session 1?
jee-correction|Which two days in November 2024 were scheduled for corrections to the JEE Main 2025 online application?
medical-quota|Does medical and dental open category fee reimbursement cover management quota admissions?
minority-freshers|How many fresh applicants are covered by the State Minority Scholarship Part II on MahaDBT?
obc-girls-attendance|What attendance is required this year for the post matric scholarship for OBC girls in professional courses?
obc-fees-cap|Which admission route does the MahaDBT OBC tuition and examination fees scheme require for professional courses?
minority-location|Can a Maharashtra resident studying outside the state apply for State Minority Scholarship Part II?
medical-renewal|What attendance is needed to renew fee reimbursement for open category medical and dental students affected by SEBC and EWS reservation?
obc-girls-stipend|What happens to eligibility if an OBC girl receiving the professional courses post matric scholarship takes another stipend?
fra-me23|On what day did the regulator approve the college postgraduate engineering fees for 2023-24?
fra-mba25|What decision on fee increases was recorded for MMCOE MBA in the FRA report for 2025-26?
fra-mba23|In which entry did the fee regulatory authority approve total college postgraduate management fees for 2023-24?""".splitlines()
)


def main():
    entries, vectors, mask = snapshot()
    cases = load(HERE / "fresh-confirmation.json")["cases"]
    before = load(HERE / "full-results.json")["rows"]
    selected = [entries[i] for i in mask]
    matrix = vectors[mask]
    by_version = defaultdict(list)
    for i, (s, _) in enumerate(selected):
        by_version[s.source.version].append(i)
    engine = connect()
    out = []
    cache = {}
    try:
        full = Local(engine, selected, matrix)
        for case, row in zip(cases, before, strict=True):
            assert case["id"] == row["id"]
            if 0 < row["passage_rank"] <= 5:
                continue
            ref = case["expect"]["evidence"][0]
            version = ref["version_id"]
            ind = by_version[version]
            fee = case["authority"] == "MAHA_FRA"
            available = fee or any(supports(selected[i][0], case) for i in ind)
            query = case["query"]
            meaning = interpret_documentary_query(query)
            oracle = None
            if fee:
                package, _, _ = full(
                    SearchRequest(
                        query="FRA fee report",
                        document_first=True,
                        filters=SearchFilters(source="MAHA_FRA", version=version),
                    )
                )
                oracle = next(
                    (i for i, r in enumerate(package.results, 1) if supports(r.evidence, case)), 0
                )
                assert oracle
            elif available:
                pinned = Local.__new__(Local)
                pinned.engine = engine
                pinned.encoder = full.encoder
                pinned.sections = {version: full.sections[version]}
                pinned.vectors = matrix[ind]
                spans, values = zip(*(selected[i] for i in ind), strict=True)
                pinned.positions = {id(s): i for i, s in enumerate(spans)}
                pinned.search = DirectSearch(spans, values, pinned.vectors, pinned.encoder)
                _, _, pool = pinned(SearchRequest(query=query))
                oracle = next((i for i, s in enumerate(pool, 1) if supports(s, case)), 0)
            eq = GLOSS[case["family"]] if case["form"] != "english" else query
            if eq not in cache:
                en = evaluate({**case, "query": eq}, full) if eq != query else row
                cache[eq] = {k: en[k] for k in ("document_rank", "pool_rank", "passage_rank")}
            stage = (
                "privacy"
                if not available
                else "dispatch"
                if fee
                else "discovery"
                if not row["pool_rank"]
                else "package"
                if not row["passage_rank"]
                else "ranking"
            )
            assert fee or any(supports(s, case) for s, _ in entries if s.source.version == version)
            out.append(
                dict(
                    id=row["id"],
                    query=query,
                    detected=asdict(detect(query)),
                    normalized=meaning.canonical,
                    constraints=meaning.explicit,
                    years=meaning.years,
                    authority=case["authority"],
                    expected=ref,
                    archived=True,
                    prior_filter_eligible=available,
                    prior_document=row["document_rank"],
                    prior_pool=row["pool_rank"],
                    prior_package=row["passage_rank"],
                    oracle_pool_rank=oracle,
                    first_failure=stage,
                    english_query=eq,
                    english_diagnostic=cache[eq],
                    english_restored=0 < cache[eq]["passage_rank"] <= 5,
                )
            )
            print(len(out), row["id"], stage, oracle, cache[eq]["passage_rank"], flush=True)
        print(Counter(r["first_failure"] for r in out))
        save(HERE / "failure-audit.json", out)
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()

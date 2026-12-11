from decimal import Decimal
from types import SimpleNamespace

import pytest
from pydantic import ValidationError

from app.chat.contracts import Context
from app.chat.query import understand
from app.knowledge.common import stable_id
from app.knowledge.corpus import academic_year, normalise, segments
from app.knowledge.embeddings import DIMENSIONS, vector_literal
from app.knowledge.evaluate import cases
from app.knowledge.remediation import frozen_cases
from app.knowledge.retrieval import (
    SearchFilters,
    SearchRequest,
    document_keywords,
    fuse,
    lexical_query,
    query_conditions,
    rerank_evidence,
)
from app.knowledge.store import EmbeddingCache
from app.knowledge.structured import add_fact, fra, scholarships
from app.knowledge.terminology import requires_confirmation


def blank_facts():
    return {"fact": {}, "evidence": {}}


def test_normalises_real_year_shapes_and_preserves_indic_text():
    assert academic_year("2026–2027") == "2026-27"
    assert academic_year("2026/25") is None
    assert academic_year(None) is None
    assert normalise("  प्रवेश\t पात्रता\r\n  शिष्यवृत्ती\u0000  ") == "प्रवेश पात्रता\nशिष्यवृत्ती"
    assert stable_id("2025-26", "0615624511T") != stable_id("2026-27", "0615624511T")


@pytest.mark.parametrize(
    "question",
    [
        "प्रवेशाची विचारपूस कोणत्या अधिकृत कक्षाकडे करावी?",
        "प्रवेशाबद्दल प्रश्न आहे. चौकशी केंद्राचे महाविद्यालयीन पान दाखवा.",
        "प्रवेशाची विचारपूस करायला कोणाशी संपर्क करावा?",
    ],
)
def test_marathi_admission_enquiry_matches_the_official_cell(question):
    keywords, _ = document_keywords(question, "institution")
    assert {"admission", "enquiry", "cell"} <= set(keywords.split())
    assert "Q44" in understand(question, Context()).intents
    unrelated, _ = document_keywords("फी भरण्याची चौकशी कुठे करावी?", "institution")
    assert "enquiry" not in unrelated.split()


def test_unpublished_claim_requires_confirmation():
    assert requires_confirmation("Can you confirm the unpublished college ranking?")
    assert requires_confirmation("अप्रकाशित क्रमवारी निश्चित सांगा.")
    assert not requires_confirmation("Where is the published institute ranking report?")


def test_chunks_keep_official_page_headings_and_labelled_table_cells():
    document = {
        "headings": ["Eligibility"],
        "text": "",
        "tables": [],
        "pages": [
            {
                "page": 484,
                "text": "Skip to content\nEligibility\nCAP admission is required.\nExceptions apply as specified below.",
                "tables": [
                    {
                        "table": 1,
                        "rows": [
                            {"row": 1, "cells": ["Choice Code", "Course Name", "Lateral Entry"]},
                            {"row": 2, "cells": ["615624510", "Computer Engineering", "12"]},
                        ],
                    }
                ],
            }
        ],
    }
    text, table = list(segments(document, lambda value: len(value.split())))
    assert text[:4] == (484, "Eligibility", None, None)
    assert "Exceptions" in text[4] and "Skip" not in text[4]
    assert table == (
        484,
        None,
        1,
        2,
        "Choice Code: 615624510; Course Name: Computer Engineering; Lateral Entry: 12",
    )


def test_fra_same_cycle_totals_and_original_institute_code():
    row = [
        "207",
        "EN6156",
        "MARATHWADA MITRA MANDAL'S COLLEGE OF ENGINEERING, KARVENAGAR, PUNE",
        "Pune",
        "ENGG",
        "Approved",
        "25-05-2026",
        "117826",
        "17674",
        "135500",
    ]
    document = {
        "pages": [],
        "text": "",
        "tables": [
            {
                "table": 1,
                "rows": [
                    {
                        "row": 1,
                        "cells": [
                            "Sr. No.",
                            "Inst ID",
                            "Inst Name",
                            "District",
                            "Stream",
                            "Status",
                            "Date of Meeting",
                            "Tuition Fee",
                            "Development Fee",
                            "Total Fee",
                        ],
                    },
                    {"row": 208, "cells": row},
                ],
            }
        ],
    }
    raw = {
        "source_url": "https://ay26-27.mahafraportal.org/?sub_type=ENGG&type=HT",
        "academic_year": "2026-27",
    }
    records = blank_facts()
    fra(records, "approved-report", raw, document)
    assert {r["fee_type"]: Decimal(r["amount"]) for r in records["fact"].values()} == {
        "tuition": Decimal(117826),
        "development": Decimal(17674),
        "approved_total": Decimal(135500),
    }
    assert set(r["academic_year"] for r in records["fact"].values()) == {"2026-27"}
    assert set(e["row_no"] for e in records["evidence"].values()) == {208}
    assert len(records["evidence"]) == 1
    row[-1] = "135000"
    with pytest.raises(ValueError, match="do not match"):
        fra(blank_facts(), "approved-report", raw, document)


def test_cutoff_accepts_decimal_precision_and_rejects_invalid_percentile():
    result = blank_facts()
    add_fact(
        result,
        "cet",
        "cutoff",
        amount="90.1234675",
        unit="PERCENTILE",
        choice_code="0615624510",
        academic_year="2026-27",
    )
    assert next(iter(result["fact"].values()))["amount"] == "90.1234675"
    with pytest.raises(ValueError, match="percentage"):
        add_fact(result, "cet", "cutoff", amount="100.0001", unit="PERCENTILE")
    with pytest.raises(ValueError, match="choice code"):
        add_fact(result, "cet", "intake", amount="12", unit="SEATS", choice_code="1234")


def test_legacy_scholarship_preserves_eligibility_without_asserting_current_cycle():
    key = "E9DDFA703C38E51A7F4D327BDEB7125DE0BA4AE1C51180C272281017EBEF6F7C"
    document = {
        "text": "\n".join(
            [
                "Rajarshi Chhatrapati Shahu Maharaj Shikshan Shulkh Shishyavrutti Yojna.",
                "Benefits",
                "Tuition and exam fees",
                "Eligibility",
                "Candidate should be Domicile of Maharashtra State.",
                "Renewal Policy",
                "Official renewal rules",
                "Documents Required",
                "CAP documents",
                "Related Documents",
            ]
        )
    }
    records = blank_facts()
    scholarships(
        records,
        "official",
        {"source_url": "https://mahadbt.maharashtra.gov.in/SchemeData/SchemeData?str=" + key},
        document,
    )
    conditions = next(
        row for row in records["fact"].values() if row["details"]["metric"] == "eligibility"
    )
    assert conditions["status"] == "PARTIALLY_VERIFIED"
    assert conditions["academic_year"] is None
    assert "Domicile of Maharashtra State" in conditions["details"]["official_text"]


def test_strict_request_contract_and_deterministic_fusion():
    with pytest.raises(ValidationError):
        SearchFilters(academic_year="2026-26")
    with pytest.raises(ValidationError):
        SearchFilters(academic_year="2026-27", latest_available=True)
    with pytest.raises(ValidationError):
        SearchRequest(mode="structured")
    filters = SearchFilters(academic_year="2027-28", route="DSE CAP", round="2", fact_kind="cutoff")
    sql, params = query_conditions(filters, fact=True)
    assert "f.academic_year = :year" in sql and "f.route=:route" in sql and "f.round=:round" in sql
    assert params["year"] == "2027-28"
    keywords, identifiers = lexical_query("०६१५६२४५११T ची शिष्यवृत्ती")
    assert "scholarship" in keywords and identifiers == ["0615624511t"]
    fused = fuse({"keyword": ["a", "b"], "semantic": ["b", "a"], "identifier": ["b"]}, {}, {})
    assert [row[0] for row in fused] == ["b", "a"]


def test_embedding_cache_resumes_for_unchanged_content(tmp_path):
    class FixtureEncoder:
        def encode(self, values):
            return [[1.0] + [0.0] * (DIMENSIONS - 1) for _ in values]

    path = tmp_path / "vectors.sqlite3"
    chunks = [{"body": "Computer Engineering", "content_hash": "abc", "tokens": 5}]
    cache = EmbeddingCache(path)
    assert cache.fill(chunks, FixtureEncoder(), 4)["generated"] == 1
    cache.close()
    cache = EmbeddingCache(path)
    try:
        assert cache.fill(chunks, FixtureEncoder(), 4)["generated"] == 0
        assert cache.get("abc").startswith("[1.0,")
        with pytest.raises(ValueError):
            vector_literal([1.0])
    finally:
        cache.close()


def test_evaluation_keeps_original_taxonomy_and_multilingual_holdout():
    queries = list(cases())
    assert len(queries) == 141
    assert len({query["category"] for query in queries}) == 47
    assert sum(query["split"] == "held_out" for query in queries) == 94
    assert {query["language"] for query in queries} >= {"en", "hi", "mr", "hi-Latn", "mr-Latn"}
    assert any(query["target"] is None for query in queries)


def test_reranking_promotes_relevant_citations_and_keeps_document_variety():
    library = SimpleNamespace(title="MMCOE Library", url="https://mmcoe.edu.in/facilities/library/")
    campus = SimpleNamespace(
        title="MMCOE Institute Planner", url="https://mmcoe.edu.in/institute-planner/"
    )
    fused = [("p1", 0.034, {}), ("p2", 0.033, {}), ("p3", 0.032, {}), ("library", 0.0325, {})]
    citations = {"p1": [campus], "p2": [campus], "p3": [campus], "library": [library]}
    docs = {"p1": "p", "p2": "p", "p3": "p", "library": "l"}
    result = rerank_evidence(fused, "college library", citations, docs, 3)
    assert [row[0] for row in result] == ["library", "p1", "p2"]


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ("Are any hostel beds free for booking today?", True),
        ("Aaj hostel mein room khaali hai?", True),
        ("आज वसतिगृहात रिकामी खोली आहे का?", True),
        ("DSE working professional mein abhi vacancies kitni hain?", True),
        ("या आठवड्यात समुपदेशनाची मोकळी वेळ आहे का?", True),
        ("Does this percentile guarantee an engineering seat?", True),
        ("Show the hostel room facilities and mess rules", False),
        ("What was the round 2 vacancy notice in 2025–26?", False),
    ],
)
def test_archive_cannot_confirm_live_or_personal_claims(query, expected):
    assert requires_confirmation(query) is expected


def test_domain_aliases_preserve_unicode_years_and_identifiers():
    keywords, codes = lexical_query(
        "२०२६–२७ अभियांत्रिकी प्रवेश क्षमता आणि इलेक्ट्रॉनिक्स पात्रता ०६१५६२४५११T"
    )
    assert {"intake", "electronics", "eligibility", "2026–27", "अभियांत्रिकी"} <= set(
        keywords.split()
    )
    assert codes == ["0615624511t"]


def test_institutional_scholarship_catalogue_matches_plural_title():
    query = "College chhatravritti portal ka link"
    institutional, _ = document_keywords(query, "institution")
    provider, _ = document_keywords(query, "scholarship")
    assert {"scholarship", "scholarships"} <= set(institutional.split())
    assert "scholarships" not in provider.split()


def test_frozen_phase_2_closure_cases_are_distinct_and_multilingual():
    frozen = frozen_cases()
    assert (
        len(frozen)
        == len({row["query"] for row in frozen})
        == len({row["id"] for row in frozen})
        == 30
    )
    assert not {row["query"] for row in frozen} & {row["query"] for row in cases()}
    assert {row["language"] for row in frozen} == {"en", "hi", "hi-Latn", "mr", "mr-Latn", "mixed"}

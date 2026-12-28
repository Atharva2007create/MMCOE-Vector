"""Synthetic Stage 4 controls. Only the archived benchmark establishes real fees."""

from uuid import uuid4

import pytest

from app.chat.contracts import Context
from app.chat.query import plan_query
from app.chat.service import ChatService
from app.core.settings import Settings
from app.knowledge.retrieval import Citation, EvidenceResult, SearchResponse

QUESTIONS = [
    ("en", "MMCOE B.Tech fee for 2025-26?"),
    ("hi", "MMCOE में B.Tech की फीस 2025-26 में कितनी है?"),
    ("mr", "MMCOE मध्ये B.Tech चे शुल्क 2025-26 मध्ये किती आहे?"),
]


@pytest.mark.parametrize("lang,q", QUESTIONS)
def test_year_scope(lang, q):
    prior = plan_query(q, Context()).context
    assert plan_query(q + " 2025/2026", prior).context.parameters.year == "2025-26"
    plan = plan_query(q + " २०२७–२८", prior)
    assert plan.context.parameters.year is None
    assert "year" in plan.missing and "year" not in plan.inherited
    assert plan_query("2023-24", plan.context).context.parameters.programme == "B.Tech"


@pytest.mark.parametrize("lang,q", QUESTIONS)
@pytest.mark.parametrize("kind", ["conflict", "stale", "unverified", "inactive"])
def test_no_unsupported_fee(lang, q, kind):
    url = "https://ay25-26.mahafraportal.org/ssi_prp_24/admin/reports/ajax/get_report_ajax.php?district=all&institute=&sub_type=ENGG&type=HT"
    source = Citation(
        title="Synthetic",
        source="MAHA_FRA",
        url=url,
        resolved_url=url,
        version="test",
        artifact="test",
        academic_year="2023-24" if kind == "stale" else "2025-26",
        examination_year=None,
        language="en",
        page=None,
        section=None,
        table_no=None,
        row_no=None,
        active=kind != "inactive",
    )

    class Knowledge:
        def search(self, request):
            rows = [
                EvidenceResult(
                    id=str(n),
                    type="fact",
                    verification="UNVERIFIED" if kind == "unverified" else "VERIFIED",
                    citations=[source],
                    academic_year="2025-26",
                    record={
                        "fee_type": "approved_total",
                        "amount": str(n),
                        "programme": "B.Tech",
                        "unit": "INR",
                    },
                )
                for n in ([500, 600] if kind == "conflict" else [500])
            ]
            return SearchResponse(availability="available", results=rows)

    answer, _ = ChatService(Knowledge(), Settings()).answer(
        q, Context(), uuid4(), response_language=lang
    )
    assert answer.status == (
        "conflicting_evidence" if kind == "conflict" else "information_unavailable"
    )
    assert answer.answer_language == lang and not answer.citations and not answer.blocks
    assert "₹" not in answer.answer

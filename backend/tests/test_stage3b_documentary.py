from app.knowledge.document_evidence_stage3b import passage_windows
from app.knowledge.documentary_query import interpret_documentary_query
from app.knowledge.retrieval import Citation, EvidenceResult


def test_documentary_query_keeps_original_and_comparison_constraints():
    question = "स्नातकोत्तर संगणक अभियांत्रिकी के २०२५–२६ और २०२६–२७ के शिक्षण शुल्क की तुलना करें। क्या इसमें विकास शुल्क शामिल नहीं है?"
    query = interpret_documentary_query(question)
    assert query.original == question
    assert query.years == ("2025-26", "2026-27")
    assert {"postgraduate", "computer engineering", "tuition fee"} <= set(query.concepts)
    assert {"comparison", "amount"} <= set(query.relationships)
    assert query.negated


def test_documentary_windows_preserve_contiguous_text_and_table_rows():
    source = Citation(
        title="Official fixture",
        source="MMCOE",
        url="https://mmcoe.edu.in/",
        resolved_url="https://mmcoe.edu.in/",
        version="v",
        artifact="a",
        academic_year=None,
        examination_year=None,
        language="en",
        page=2,
        section="Rules",
        table_no=None,
        row_no=None,
        active=True,
    )
    original = (
        ("policy information " * 27)
        + "\nThe programme requires\nprior approval.\n"
        + ("continued notes " * 24)
    )
    row = EvidenceResult(
        id="chunk",
        type="chunk",
        verification="VERIFIED",
        citations=[source],
        content=original,
    )
    windows = passage_windows(row)
    assert any("requires\nprior approval" in window.quote for window in windows)
    assert all(window.quote == original[window.start : window.end] for window in windows)
    table = row.model_copy(
        update={"citations": [source.model_copy(update={"table_no": 3, "row_no": 2})]}
    )
    assert [window.quote for window in passage_windows(table)] == [original]

"""Offline checks of the full-corpus admission and scoring boundaries."""

from types import SimpleNamespace

import numpy as np
import pytest
from full_confirmation import FORMS, Local, allowed, summary
from supplement import valid
from test_scope_selection import evidence


@pytest.mark.parametrize(
    ("body", "state", "keep"),
    [
        ("Name of Member: Test Example; Designation in Club: Secretary", "VERIFIED", False),
        ("Placement list of students", "VERIFIED", False),
        ("Enrolment no: XX030023", "VERIFIED", False),
        ("A policy concerning exams", "WITHHELD", False),
        ("An unconfirmed fee schedule", "CONFLICTING", False),
        ("Department rules", "VERIFIED", True),
    ],
)
def test_retrieval_mask(body, state, keep):
    s = evidence(body, status=state)
    s.source.resolved_url = s.source.url
    assert allowed(s, body) == keep
    s.source.resolved_url = "https://mmcoe.edu.in/reports/internships-2025.xlsx"
    assert not allowed(s, body)


def test_vector_integrity():
    assert valid(np.eye(4))
    assert not valid(np.array([[0.0, 0.0]]))
    assert not valid(np.array([[np.nan, 1.0]]))


def test_form_gate_independent_of_overall_score():
    rows = [
        dict(
            form=f,
            authority="MMCOE",
            status="available",
            document_rank=1,
            passage_rank=1,
            pool_rank=1,
            privacy_failure=False,
            source_conflict=False,
            latency_ms=10,
        )
        for f in sorted(FORMS)
        for _ in range(10)
    ]
    for row in rows[:2]:
        row.update(document_rank=11, passage_rank=7)
    report = summary(rows)
    assert report["gates"]["doc5"] and report["gates"]["p5"]
    assert not report["gates"]["each_form_doc5"]
    assert report["total"]["package"] == 70 and report["total"]["p5"] == 68


def test_exact_dispatch_never_reranks():
    token = object()
    local = Local.__new__(Local)
    local.search = SimpleNamespace(query=lambda *_: (token, {"exact_rows": True}, [None]))
    local.engine = None
    assert local(None)[0] is token

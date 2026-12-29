"""Private hybrid lookup must fail closed to the normal search scope."""

from dataclasses import replace
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from app.chat.contracts import Parameters
from edition import EditionNavigator
from locator import book
from runtime import ReadyNavigator
from test_locator import PAGE

DOC = replace(PAGE, title="Robotics Laboratory Facilities", status="VERIFIED")
REQUEST = "Where is the official page for Robotics Laboratory Facilities?"


def scoped(*docs, question=REQUEST, **params):
    selector = object.__new__(ReadyNavigator)
    selector.index = {"robotics": [(book(e), "", e) for e in docs]}
    selector.parameters = Parameters(**params)
    selector.knowledge = SimpleNamespace(elapsed=0)
    selector.audit = {}
    fields = {"topic": "institution"}
    with patch.object(EditionNavigator, "lookup") as original:
        selector.lookup(SimpleNamespace(original_query=question), "hybrid", fields)
    assert fields == {"topic": "institution"}
    return original.call_args.args[2]


def test_title_restricts_existing_hybrid_query():
    assert scoped(DOC) == {
        "topic": "institution",
        "source": "MMCOE",
        "version": DOC.version,
        "verification": "VERIFIED",
    }


@pytest.mark.parametrize(
    "docs",
    [
        [PAGE],
        [replace(DOC, status="UNVERIFIED")],
        [replace(DOC, final_url="https://mmcoe.edu.in/other/")],
        [DOC, replace(DOC, version="other", url=DOC.url + "other/")],
    ],
)
def test_unresolved_or_ineligible(docs):
    assert scoped(*docs) == {"topic": "institution"}


def test_explicit_scope_never_overridden():
    for params in (
        {"year": "2025-26"},
        {"route": "DSE CAP"},
        {"branches": ("Electrical Engineering",)},
    ):
        assert scoped(DOC, **params) == {"topic": "institution"}
    assert scoped(DOC, question=REQUEST + " 2025-26") == {"topic": "institution"}

"""Local behavioral checks for the isolated selector. No model downloads or API calls."""

from types import SimpleNamespace

import numpy as np
import pytest
from app.knowledge.retrieval import SearchFilters, SearchRequest
from concepts import understand
from integrated import Integrated
from native_view import canonical, consistent, native_tag
from passage_choice import PassageChoice, allowed, compact, interleave, private_list
from test_integrated import Encoder, published


@pytest.mark.parametrize(
    ("source", "english", "valid"),
    [
        ("CAP II २०२२–२३ MBA शुल्क", "CAP II MBA fees for 2022-23", True),
        ("CAP II २०२२–२३ MBA शुल्क", "CAP II MBA fees for 2023-24", False),
        ("FRA २०२०–२१ शुल्क", "Fee for 2020-21", False),
        ("CAP B.Tech २०२४–२५", "CAP MBA fee 2024-25", False),
        ("OBC शुल्क ५०%", "OBC fee 5%", False),
        ("NTA तारीख १५/०२/२०२७", "NTA date 15 / 02 / 2027", True),
        ("OBC १००", "EWS 100", False),
        ("तारीख", "<unk>", False),
        ("तारीख", "", False),
    ],
)
def test_validation(source, english, valid):
    assert consistent(source, english) == valid


def test_variants_preserve_original():
    q = "२०२४–२५ या वर्षातील महाविद्यालयीन ग्रंथालय कुठे आहे?"
    assert canonical(q).startswith("2024-25")
    assert native_tag(q) == "mar_Deva"
    assert native_tag("Mahavidyalayache granthalay kuthe aahe?") is None
    assert native_tag("इस महाविद्यालय का पुस्तकालय कहाँ है?") == "hin_Deva"


def test_clips_and_order():
    text = " ".join(["preamble"] * 70 + ["admission", "payment", "terms", "apply"])
    assert "payment" in compact(text, {"payment"}, 6)
    assert compact(text, {"payment"}, 6) in text
    assert list(interleave([1, 2, 3], [3, 2], [3, 4])) == [1, 3, 2, 4]


def test_exclude_name_blocks_and_preserve_institutional_prose():
    assert private_list("Person One\nPerson Two\nPerson Three\nPerson Four")
    assert not private_list("The registration window opens next term.")


def item(content, version="example", year="2024-25"):
    span = published(content, host="mmcoe.edu.in", src="MMCOE")
    span.source.academic_year = year
    span.row.academic_year = year
    span.source.version = version
    span.row.verification = "VERIFIED"
    span.row.programme = None
    return span


def test_hard_constraints_are_applied_before_pair_scoring():
    window = item("Sample")
    query = "Fee approval 2024-25"
    p = understand(query).profile
    req = SearchRequest(query=query)
    assert allowed(window, req, p)
    assert not allowed(item("Fee", year="2022-23"), req, p)
    assert not allowed(item("Fee", year=None), req, p)
    assert not allowed(
        window, SearchRequest(query=query, filters=SearchFilters(source="MAHA_CET")), p
    )
    for field, value in [("version", "other"), ("programme", "B.Tech")]:
        window.row.programme = "MBA"
        request = req.model_copy(
            update={"filters": SearchFilters.model_construct(**{field: value})}
        )
        assert not allowed(window, request, p)
    window.row.verification = "CONFLICTING"
    assert not allowed(window, req, p)


def test_pair_budget_and_retained_provenance():
    spans = [item(f"Library reference {n} and access requirements.", str(n)) for n in range(33)]
    spans.append(item("Person One\nPerson Two\nPerson Three\nPerson Four", "private"))
    base = Integrated(
        None,
        [(s, s.quote) for s in spans],
        np.tile([1.0, 0.0], (len(spans), 1)),
        list(range(len(spans))),
        Encoder(),
    )
    calls = []

    def model(q, items):
        calls.append((q, items))
        return np.arange(len(items))

    selector = PassageChoice(base, model, budget=6)
    package, trace, pool = selector(SearchRequest(query="Which library reference is required?"))
    assert trace["pairs"] == 6 and len(calls) == 1
    assert len(package.results) == 24
    assert all(s.source.version != "private" for s in pool)
    assert all("Person One" not in body for body in calls[0][1])
    assert all(any(item.evidence is source for source in spans) for item in package.results)


def test_special_decisions_bypass_both_models():
    def fail(*args):
        raise AssertionError("Should not run inference")

    service = PassageChoice.__new__(PassageChoice)
    service.base = lambda req: (
        SimpleNamespace(availability="clarification_required"),
        {"decision": "clarify_programme"},
        [],
    )
    service.model = service.translator = fail
    pkg, t, _ = service(SearchRequest(query="अर्जाची शेवटची तारीख कोणती आहे?"))
    assert t["decision"] == "clarify_programme" and pkg.availability == "clarification_required"

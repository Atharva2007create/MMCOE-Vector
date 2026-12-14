from app.chat.contracts import Context, Parameters
from app.chat.evidence_contract import ProposedClaim, Verdict, build_evidence, verify_claim
from app.chat.query import plan_query
from app.chat.task_plan import Origin, Task, build_task_plan
from app.knowledge.retrieval import Citation, EvidenceResult


def test_task_keeps_explicit_year_and_clears_incompatible_inherited_admission_keys():
    prior = Context(
        intents=("Q06",),
        requested_field="cutoff",
        parameters=Parameters(
            year="2025-26",
            programme="B.Tech",
            branches=("Computer Engineering",),
            route="CAP",
            round="1",
            seat="GOPENH",
        ),
    )
    plan = build_task_plan(plan_query("What about 2026-27 instead?", prior), prior)
    assert plan.query.context.parameters.year == "2026-27"
    assert plan.provenance["year"] == Origin.EXPLICIT
    assert plan.query.context.parameters.route is None
    assert plan.provenance["route"] == Origin.CLEARED
    assert plan.route == Task.CLARIFICATION


def test_tasks_keep_locators_separate_from_supported_documentary_facts():
    context = Context()
    locator = build_task_plan(
        plan_query("Find the official departmental library page", context), context
    )
    fact = build_task_plan(plan_query("Does the hostel have fire protection?", context), context)
    assert locator.route == Task.LOCATOR
    assert fact.route == Task.DOCUMENTARY_FACT


def test_verified_package_rejects_unbound_years_ids_and_missing_exceptions():
    statement = "Laboratory access is available to enrolled students."
    qualified = statement + " Access is closed during scheduled inspection."
    source = Citation(
        title="Laboratory access",
        source="MMCOE",
        url="https://mmcoe.edu.in/test-fixture/",
        resolved_url="https://mmcoe.edu.in/test-fixture/",
        version="active",
        artifact="a",
        academic_year="2026-27",
        examination_year=None,
        language="en",
        page=1,
        section="Access",
        table_no=None,
        row_no=None,
        active=True,
    )
    item = EvidenceResult(
        id="safe", type="chunk", verification="VERIFIED", content=qualified, citations=[source]
    )
    proof = build_evidence("E1", "laboratory_access", item, statement, qualification=qualified)
    assert proof is not None
    bundle = {proof.identifier: proof}
    exact = ProposedClaim(evidence_id="E1", text=qualified)
    omitted = ProposedClaim(evidence_id="E1", text=statement)
    assert (
        verify_claim(exact, bundle, relationship="laboratory_access", academic_year="2026-27")
        == Verdict.DIRECT
    )
    assert verify_claim(omitted, bundle, relationship="laboratory_access") == Verdict.PARTIAL
    assert (
        verify_claim(exact, bundle, relationship="laboratory_access", academic_year="2027-28")
        == Verdict.INAPPLICABLE
    )
    assert verify_claim(exact, bundle, relationship="office_access") == Verdict.INAPPLICABLE
    missing = ProposedClaim(evidence_id="E2", text=qualified)
    assert verify_claim(missing, bundle, relationship="laboratory_access") == Verdict.INSUFFICIENT
    contradictory = build_evidence(
        "E1",
        "laboratory_access",
        item.model_copy(update={"verification": "CONFLICTING"}),
        statement,
    )
    assert (
        verify_claim(exact, {"E1": contradictory}, relationship="laboratory_access")
        == Verdict.CONTRADICTORY
    )

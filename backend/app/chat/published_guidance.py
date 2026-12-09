"""Read-only advisory rules tied to the archived source version and passages."""

import re
from decimal import Decimal

CET_VERSION = "d8dd7c4b17eb4be3ee0d15c84124d40a0c48aac3e24c5993b390e05a7581982c"
CET_YEAR = "2026-27"
RAJARSHI_VERSION = "d451417ef9714df09053c74220865c1d953f1ef64441c1496eaabf497fc784f8"

CAP_CATEGORIES = {
    "SC": (
        98,
        "Caste/Tribe validity certificate",
        "Caste or tribe certificate and validity certificate.",
    ),
    "ST": (
        98,
        "Caste/Tribe validity certificate",
        "Caste or tribe certificate and validity certificate.",
    ),
    "EWS": (99, "Proforma", "EWS eligibility certificate (Proforma V) valid for 2026–27."),
    "PWD": (
        99,
        "Persons with",
        "Disability certificate in the prescribed proforma and candidate domicile certificate.",
    ),
}
NCL = (
    98,
    "Non creamy layer",
    "Caste certificate, caste validity certificate and non-creamy-layer certificate valid through 31 March 2027.",
)
CAP_CANDIDATURE = {
    "A": (
        "Domicile/Birth/Leaving",
        "Candidate domicile, birth or leaving certificate supporting Type A.",
    ),
    "B": (
        "Domicile certificate of candidate/father/mother",
        "Maharashtra domicile certificate of the candidate or either parent.",
    ),
    "C": (
        "Central Government",
        "Employer certificate in Proforma A for the parent’s central-government posting in Maharashtra.",
    ),
    "D": (
        "retired employee stating",
        "Employer certificate in Proforma B or the retired employee’s settlement undertaking and supporting evidence.",
    ),
    "E": (
        "mother tongue of the candidate",
        "Border-area certificate (G1) and Marathi mother-tongue certificate (G2).",
    ),
}
ACADEMIC = {
    "FY": (
        21,
        "Physics and Mathematics",
        45,
        40,
        "10+2 with Physics, Mathematics and an approved third subject, plus a nonzero PCM MHT-CET 2026 score for Maharashtra candidature.",
    ),
    "FY_AI": (
        28,
        "preference shall be given",
        45,
        40,
        "For the PCM path, a qualifying 10+2 subject aggregate and a positive JEE Main score or nonzero PCM MHT-CET 2026 score. JEE Main takes preference.",
    ),
    "DSE": (
        31,
        "Diploma Course in Engineering",
        45,
        40,
        "The diploma path requires an approved engineering or technology diploma of at least three years, or two years through lateral entry. The B.Sc. and D.Voc. paths have separate conditions.",
    ),
    "M.Tech": (
        59,
        "Bachelor Degree in",
        50,
        45,
        "The degree must meet the university’s relevant discipline and recognition requirements. The published GATE/GPAT and sponsorship alternatives have separate conditions.",
    ),
    "MBA": (
        53,
        "minimum three year",
        50,
        45,
        "A recognised bachelor’s degree of at least three years. The Maharashtra candidature path requires a nonzero MAH-MBA/MMS-CET 2026 score.",
    ),
}
CANDIDATURE = {
    "A": (
        11,
        "Type Eligibility Criterion",
        "Recognised qualifying examinations in Maharashtra and the candidate’s Maharashtra domicile or birth. The qualifying examinations differ by programme and entry year.",
    ),
    "B": (
        12,
        "does not fall in Type A",
        "Applicants outside Type A need a Maharashtra domicile certificate for themselves or a parent.",
    ),
    "C": (
        12,
        "reported to",
        "Applicants outside Types A and B need a parent employed by the central government or its undertaking who reported to a Maharashtra posting before the CAP application deadline.",
    ),
    "D": (
        12,
        "employee or retired employee",
        "Applicants outside Types A, B and C need a parent employed or retired by the Maharashtra government or its undertaking.",
    ),
    "E": (
        12,
        "mother tongue is Marathi",
        "Type E depends on the Maharashtra–Karnataka border area, Marathi mother tongue and route-specific qualifying examinations.",
    ),
    "All India": (
        14,
        "having Indian nationality",
        "Indian nationality is the published All India candidature condition. The programme’s separate entrance and allocation rules still apply.",
    ),
}


def source_passage(service, evidence, topic, version, query, marker, page=None, section=None):
    fields = {"topic": topic, "version": version}
    if version == CET_VERSION:
        fields["academic_year"] = CET_YEAR
    matches = service.lookup(evidence, "keyword", fields, query, limit=25)
    for item in matches:
        if marker.casefold() not in " ".join((item.content or "").casefold().split()):
            continue
        citations = [
            cite
            for cite in item.citations
            if (page is None or cite.page == page) and (section is None or cite.section == section)
        ]
        if citations:
            return item.model_copy(update={"citations": citations})
    return None


def cap_checklist(service, evidence, params):
    if params.year != CET_YEAR or params.route not in {"CAP", "DSE CAP"}:
        return False
    if params.programme not in {None, "B.Tech", "MBA", "M.Tech"}:
        return False
    scope = f"{params.programme or 'Engineering'} · {params.route} · {CET_YEAR}"
    base = source_passage(
        service,
        evidence,
        "admission",
        CET_VERSION,
        "SSC qualifying examination mark sheet Indian Nationality",
        "Indian Nationality",
        page=97,
    )
    if not base:
        return False
    qualification = (
        "relevant bachelor’s degree marksheets"
        if params.programme in {"MBA", "M.Tech"}
        else "diploma, B.Sc. or other applicable qualifying marksheets"
        if params.route == "DSE CAP"
        else "applicable HSC or equivalent marksheet or qualifying diploma marksheet"
    )
    evidence.add(
        "document_checklist",
        f"{scope}. CAP application: SSC marksheet, {qualification}, qualifying-examination marksheet and proof of Indian nationality for domestic candidates.",
        [base],
        {"stage": "CAP application", "requirement": "mandatory"},
    )
    evidence.add(
        "document_item",
        "Provide the applicable entrance scorecard where the selected qualification path uses one. A school leaving certificate is required when used to substantiate a claim.",
        [base],
        {"stage": "CAP application", "requirement": "conditional"},
    )
    row = CAP_CATEGORIES.get(params.category)
    if params.category in {"OBC", "VJNT", "SBC", "SEBC"}:
        row = NCL
    if row:
        page, marker, documents = row
        cite = source_passage(
            service, evidence, "admission", CET_VERSION, marker, marker, page=page
        )
        if cite:
            evidence.add(
                "document_item",
                f"For a {params.category} claim: {documents}",
                [cite],
                {"stage": "CAP application", "requirement": "conditional"},
            )
    candidature = CAP_CANDIDATURE.get(params.candidature)
    if candidature:
        marker, documents = candidature
        key = f"Type of Candidate {params.candidature} {documents}"
        cite = source_passage(service, evidence, "admission", CET_VERSION, key, marker, page=98)
        if (
            params.candidature == "C"
            and cite
            and "central government" not in cite.content.casefold()
        ):
            cite = None
        if cite:
            evidence.add(
                "document_item",
                f"For a Type {params.candidature} claim: {documents}",
                [cite],
                {"stage": "CAP application", "requirement": "conditional"},
            )
    evidence.limits.append(
        "This is the published CAP application checklist for the selected scope. Confirm category evidence, any additional claims and the institute reporting checklist separately."
    )
    return True


def academic_guidance(service, evidence, params, query):
    if params.year != CET_YEAR or params.route not in {None, "CAP", "DSE CAP"}:
        return False
    if not params.programme and params.route != "DSE CAP":
        return False
    key = params.programme
    if params.route == "DSE CAP" and params.programme in {None, "B.Tech"}:
        key = "DSE"
    elif params.route == "DSE CAP":
        return False
    elif key == "B.Tech":
        key = "FY_AI" if params.candidature == "All India" else "FY"
    rule = ACADEMIC.get(key)
    if not rule:
        return False
    page, marker, standard, concession, conditions = rule
    citation = source_passage(
        service,
        evidence,
        "admission",
        CET_VERSION,
        f"{marker} {conditions}",
        marker,
        page=page,
    )
    if not citation:
        return False
    scope = f"{params.programme or 'B.Tech'} · {params.route or 'CAP criteria'} · {CET_YEAR}"
    if not params.candidature and key in {"FY", "MBA"}:
        scope += " · Maharashtra candidature pathway"
    evidence.add(
        "admission_rule",
        f"{scope}. {conditions} The published marks thresholds are {standard}% and {concession}% for eligible Maharashtra concessions.",
        [citation],
    )
    applicable_aggregate = (
        params.qualification == "hsc"
        and re.search(
            r"(?:qualifying.subject|hsc).{0,25}aggregate|aggregate.{0,15}hsc", query, re.I
        )
        if key in {"FY", "FY_AI"}
        else params.qualification == ("diploma" if key == "DSE" else "bachelor")
    )
    if (
        applicable_aggregate
        and params.measure == "percentage"
        and params.merit is not None
        and 0 <= params.merit <= 100
    ):
        state = (
            "satisfied"
            if params.merit >= standard
            else "not_satisfied"
            if params.merit < concession
            else "official_verification_required"
        )
        outcome = {
            "satisfied": "The supplied qualifying marks meet the standard threshold.",
            "not_satisfied": "The supplied qualifying marks fall below both thresholds for this path.",
            "official_verification_required": "The supplied qualifying marks meet the lower threshold. Maharashtra concession eligibility needs confirmation.",
        }
        evidence.add(
            "eligibility_component",
            outcome[state],
            [citation],
            {"condition": "qualifying_marks", "outcome": state},
        )
    evidence.limits.append(
        "An academic marks check is advisory. Confirm citizenship, the qualification path, subject or degree requirements, and applicable entrance results. Meeting requirements does not guarantee a seat."
    )
    return True


def candidature_guidance(service, evidence, params, query):
    if params.year != CET_YEAR or not params.candidature:
        return False
    page, marker, condition = CANDIDATURE[params.candidature]
    cite = source_passage(
        service,
        evidence,
        "admission",
        CET_VERSION,
        f"{marker} {condition}",
        marker,
        page=page,
    )
    if not cite:
        return False
    outcome = "additional_information_required"
    if params.candidature == "All India":
        if re.search(r"\bI am an Indian citizen\b", query, re.I):
            outcome = "appears_satisfied"
        elif re.search(r"\bI am not an Indian citizen\b", query, re.I):
            outcome = "not_satisfied"
    if (
        params.candidature == "B"
        and re.search(r"\bI do not meet Type A\b", query, re.I)
        and re.search(
            r"\b(?:I have|my (?:father|mother) has) a Maharashtra domicile certificate\b",
            query,
            re.I,
        )
    ):
        outcome = "appears_satisfied"
    evidence.add(
        "candidature_rule",
        f"{CET_YEAR} · {params.candidature} candidature. {condition}",
        [cite],
        {"outcome": outcome},
    )
    evidence.limits.append(
        "Candidature requires official document verification. Supply only the relevant conditions, without certificate numbers or identifying details."
    )
    return True


def reimbursement(tuition, exam, rate):
    """Estimate published covered components without changing the upfront total."""
    tuition, exam, rate = map(Decimal, (tuition, exam, rate))
    if any(not amount.is_finite() or amount < 0 for amount in (tuition, exam, rate)) or rate > 1:
        raise ValueError("Invalid reimbursement inputs")
    return (tuition + exam) * rate


def rajarshi_guidance(service, evidence, params, query):
    if (
        params.scheme != "Rajarshi"
        or params.category not in {"EBC", "EWS"}
        or params.year != "2025-26"
    ):
        return False
    notice = source_passage(
        service,
        evidence,
        "scholarship",
        RAJARSHI_VERSION,
        "2025-26 fresh applications 2026-27 portal",
        "Academic Year 2025-26",
        section="Notice",
    )
    conditions = source_passage(
        service,
        evidence,
        "scholarship",
        RAJARSHI_VERSION,
        "Family Annual Income attendance Maharashtra Domicile Eligibility",
        "not be more than 8 Lakhs",
        section="Eligibility",
    )
    benefits = source_passage(
        service,
        evidence,
        "scholarship",
        RAJARSHI_VERSION,
        "tution exam fee male female disbursed",
        "Female 100% 100%",
        section="Benefits",
    )
    if not (notice and conditions and benefits):
        return False
    if (
        (params.income is not None and params.income > 800000)
        or params.route in {"ACAP", "M.Tech ACAP", "DSE ACAP", "DSE WP ACAP"}
        or params.quota in {"MANAGEMENT QUOTA", "INSTITUTIONAL QUOTA"}
    ):
        outcome = "not_satisfied"
    else:
        outcome = "additional_information_required"
    evidence.add(
        "scholarship_rule",
        "Rajarshi Chhatrapati Shahu Maharaj Shikshan Shulkh Shishyavrutti Yojna (technical education, 2025–26). The archived rule requires Indian nationality, Maharashtra domicile, eligible EBC/EWS CAP admission in a recognised programme, family income up to ₹8 lakh, no concurrent scholarship or stipend, at most two beneficiaries from the family, and a course gap under two years. The previous-semester attendance threshold is 50%, with a first-semester exception for fresh entrants.",
        [conditions, notice],
        {"outcome": outcome},
    )
    evidence.add(
        "scholarship_benefits",
        "Published coverage is 50% of tuition and exam fees for male students and 100% for female students, paid in two instalments through MahaDBT after approval.",
        [benefits],
    )
    documents = source_passage(
        service,
        evidence,
        "scholarship",
        RAJARSHI_VERSION,
        "fresh application renewal Maharashtra CAP family certificate marksheet",
        "For Fresh Application",
        section="Documents Required",
    )
    if documents:
        evidence.add(
            "scholarship_documents",
            "Fresh applicants need SSC and later marksheets, Maharashtra domicile evidence, prior-year income evidence, the family-beneficiary undertaking and the CAP document. Renewal requires prior-year income evidence and marksheet.",
            [documents],
        )
    # Only an explicitly labelled example can use applicant-provided fee amounts.
    example = re.search(
        r"\bhypothetical tuition\s+(\d{1,8}(?:\.\d{1,2})?)\s+exam fee\s+(\d{1,8}(?:\.\d{1,2})?)\b",
        query,
        re.I,
    )
    group = re.search(r"\b(female|male) student\b", query, re.I)
    if example and group and outcome != "not_satisfied":
        rate = "1" if group[1].casefold() == "female" else "0.5"
        amount = reimbursement(*example.groups(), rate)
        evidence.add(
            "scholarship_example",
            f"The covered components in that hypothetical example total ₹{amount:.2f}.",
            [benefits],
        )
    evidence.limits.append(
        "The official application is linked from the cited MahaDBT scheme. Confirm the application window, individual eligibility, approval and actual payable fees separately."
    )
    return True

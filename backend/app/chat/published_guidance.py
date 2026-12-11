"""Read-only advisory rules tied to the archived source version and passages."""

import re
from decimal import Decimal

CET_VERSION = "d8dd7c4b17eb4be3ee0d15c84124d40a0c48aac3e24c5993b390e05a7581982c"
CET_YEAR = "2026-27"
RAJARSHI_VERSION = "d451417ef9714df09053c74220865c1d953f1ef64441c1496eaabf497fc784f8"
PANJABRAO_VERSION = "1f5c29c02d20ad46d5089a371bc3c4bbeed273ef3d80a933bf208b34d9872546"
SC_VERSION = "be4398c4030619103b7e61ed323369a98a5abfa62e492fcd0e6132f4e1315f32"
CONTACT_VERSION = "455c99fdef4e2b60059ec2ee717996c01b990583eadf92a0afe15c5cc07c4f11"

PROFILE_FIELD = re.compile(r"(?<![\w-])([a-z][a-z -]{1,65})\s*:\s*(yes|no)\b", re.I)


def declared_condition(query, label):
    values = set(re.findall(rf"(?<![\w-]){re.escape(label)}\s*:\s*(yes|no)\b", query, re.I))
    values = {value.lower() for value in values}
    return values.pop() == "yes" if len(values) == 1 else None


def condition_outcome(conditions):
    if any(value is False for value in conditions.values()):
        return "not_satisfied"
    if any(value is None for value in conditions.values()):
        return "additional_information_required"
    return "appears_satisfied"


def add_assessment(evidence, kind, conditions, citation):
    if all(value is None for value in conditions.values()):
        return
    result = condition_outcome(conditions)
    details = {
        key: "missing" if value is None else "yes" if value else "no"
        for key, value in conditions.items()
    }
    statement = ", ".join(f"{key}: {value}" for key, value in details.items())
    evidence.add(
        kind,
        f"Preliminary result: {result.replace('_', ' ')}. {statement}. Official verification is required.",
        [citation],
        {"outcome": result, **details},
    )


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


def staged_checklist(service, evidence, params, query):
    if params.year != CET_YEAR:
        return False
    institutional = (
        params.route in {"ACAP", "DSE ACAP", "M.Tech ACAP"} or params.quota == "INSTITUTIONAL QUOTA"
    )
    if institutional:
        cite = source_passage(
            service,
            evidence,
            "admission",
            CET_VERSION,
            "institutional quota vacant seats after cap verification then institution",
            "verification of documents and then to the institution",
            page=93,
        )
        if not cite:
            return False
        route = (
            "Institutional quota"
            if params.quota == "INSTITUTIONAL QUOTA"
            else "Vacant seats after CAP"
            if re.search(r"\bacap\b|against cap", query, re.I)
            else "Institute-level admission"
        )
        evidence.add(
            "document_checklist",
            f"{params.programme or 'Technical programme'} · {route} · {CET_YEAR}. Obtain document verification through the Competent Authority and apply to the institute under its notified process.",
            [cite],
            {"stage": "registration and verification", "requirement": "mandatory"},
        )
        evidence.add(
            "document_item",
            "Use the institute's notice for its application form, programme-specific originals and admission confirmation instructions.",
            [cite],
            {"stage": "institute reporting", "requirement": "institution_confirmation_required"},
        )
        service.admission_contact(evidence)
        evidence.limits.append(
            "The statewide rule does not give a complete MMCOE programme-specific institute-level checklist."
        )
        return True
    if params.route not in {"CAP", "DSE CAP"}:
        return False
    stages = []
    if re.search(r"\bverification\b|facilitation centre", query, re.I):
        stages.append(
            (
                76,
                "produce all original documents",
                "Bring the signed application printout, the originals supporting the application claims and a photocopy set under the notified verification method.",
                "verification",
            )
        )
    if re.search(r"report|confirm|allot|accept", query, re.I):
        stages.extend(
            [
                (
                    78,
                    "report to the allotted institute",
                    "Complete the authority's prescribed seat acceptance or self-scrutiny before reporting when applicable.",
                    "seat acceptance",
                ),
                (
                    87,
                    "submitting required documents in original",
                    "Submit the required original documents supporting your claims at the allotted institute and pay the requisite fee on schedule to confirm admission.",
                    "institute reporting and confirmation",
                ),
            ]
        )
    if not stages:
        return False
    for page, marker, guidance, stage in stages:
        cite = source_passage(
            service, evidence, "admission", CET_VERSION, marker, marker, page=page
        )
        if cite:
            evidence.add(
                "document_item", guidance, [cite], {"stage": stage, "requirement": "mandatory"}
            )
    return False  # Also include the applicable CAP application and conditional category checklist.


def academic_guidance(service, evidence, params, query):
    institute_route = (
        params.route in {"ACAP", "DSE ACAP", "M.Tech ACAP"} or params.quota == "INSTITUTIONAL QUOTA"
    )
    if params.year != CET_YEAR or (
        params.route not in {None, "CAP", "DSE CAP"} and not institute_route
    ):
        return False
    lateral = params.route in {"DSE CAP", "DSE ACAP"}
    if not params.programme and not lateral:
        return False
    key = params.programme
    if lateral and params.programme in {None, "B.Tech"}:
        key = "DSE"
    elif lateral:
        return False
    elif key == "B.Tech":
        key = "FY_AI" if params.candidature == "All India" else "FY"
    if key == "FY" and not institute_route and params.qualification in {"diploma", "d.voc", "dvoc"}:
        marker = (
            "minimum three years Diploma"
            if params.qualification == "diploma"
            else "same or allied sector"
        )
        cite = source_passage(service, evidence, "admission", CET_VERSION, marker, marker, page=22)
        if not cite:
            return False
        annual = {"indian citizenship": declared_condition(query, "indian citizenship")}
        if params.qualification == "diploma":
            text = "The Maharashtra first-year B.Tech diploma path requires a passed engineering or technology diploma of at least three years. The published marks threshold is 45%, or 40% with a verified applicable Maharashtra concession."
            annual["three-year engineering or technology diploma passed"] = declared_condition(
                query, "three-year engineering or technology diploma passed"
            )
            if (
                params.measure == "percentage"
                and params.merit is not None
                and 0 <= params.merit <= 100
            ):
                concession = declared_condition(query, "maharashtra concession verified")
                annual["published marks threshold"] = (
                    True if params.merit >= 45 else False if params.merit < 40 else concession
                )
            else:
                annual["published marks threshold"] = None
        else:
            text = "The Maharashtra first-year B.Tech D.Voc. path requires a passed three-year Diploma of Vocation in the same or an allied sector."
            annual["three-year d.voc in same or allied sector passed"] = declared_condition(
                query, "three-year d.voc in same or allied sector passed"
            )
        evidence.add("admission_rule", f"{CET_YEAR}. {text}", [cite])
        add_assessment(evidence, "eligibility_component", annual, cite)
        evidence.limits.append(
            "Confirm candidature, documents and route-specific selection requirements with the authority."
        )
        return True
    if (
        key == "FY"
        and not institute_route
        and re.search(r"\bPCB\b|physics.{0,12}chemistry.{0,12}biology", query, re.I)
    ):
        cite = source_passage(
            service,
            evidence,
            "admission",
            CET_VERSION,
            "Physics Chemistry Biology PCB MHT CET eligible following Courses",
            "Physics, Chemistry and Biology (PCB)",
            page=22,
        )
        if cite:
            evidence.add(
                "admission_rule",
                "The 2026–27 Maharashtra PCB entrance path is restricted to specified disciplines. Check the programme against the brochure’s listed disciplines before treating a PCB result as eligible.",
                [cite],
            )
            evidence.limits.append(
                "Confirm the exact discipline and subject combination with the admission authority."
            )
            return True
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
    if key == "M.Tech" and re.search(r"\bsponsor|\bwork experience\b", query, re.I):
        alternate = source_passage(
            service,
            evidence,
            "admission",
            CET_VERSION,
            "sponsored candidates two years work experience",
            "For sponsored candidates",
            page=60,
        )
        if alternate:
            evidence.add(
                "admission_rule",
                "The archived sponsored M.Tech pathway lists at least two years of full-time relevant work experience with a qualifying employer. The separately listed experience-only pathway is restricted to institute-level admission.",
                [alternate],
            )
    if key == "MBA" and params.candidature == "All India":
        alternate = source_passage(
            service,
            evidence,
            "admission",
            CET_VERSION,
            "non zero positive score CAT CMAT XAT ATMA MAT GMAT",
            "non zero positive score",
            page=54,
        )
        if alternate:
            evidence.add(
                "admission_rule",
                "The All India first-year MBA route lists a nonzero positive score on an applicable CET, CAT, CMAT, XAT, ATMA, MAT or GMAT exam.",
                [alternate],
            )
    if institute_route:
        institutional_cite = source_passage(
            service,
            evidence,
            "admission",
            CET_VERSION,
            "institutional eligibility criteria candidates institute level",
            "candidates fulfilling the eligibility criteria",
            page=93,
        )
        if not institutional_cite:
            return False
        evidence.add(
            "admission_rule",
            "The notified government eligibility criteria also apply to institutional admissions. The institute uses its published process and merit rules.",
            [institutional_cite],
        )
    scope = f"{params.programme or 'B.Tech'} · {params.route or 'CAP criteria'} · {CET_YEAR}"
    if not params.candidature and key in {"FY", "MBA"}:
        scope += " · Maharashtra candidature pathway"
    evidence.add(
        "admission_rule",
        f"{scope}. {conditions} The published marks thresholds are {standard}% and {concession}% for eligible Maharashtra concessions.",
        [citation],
    )
    extra_conditions = {
        "FY": ("physics", "mathematics", "approved third subject", "nonzero pcm mht-cet"),
        "FY_AI": (
            "physics",
            "mathematics",
            "approved third subject",
            "qualifying jee main or pcm mht-cet",
        ),
        "DSE": ("recognised engineering diploma", "qualifying diploma duration"),
        "M.Tech": (
            "recognised relevant degree",
            "university subject requirement",
            "applicable gate gpat or sponsorship",
        ),
        "MBA": ("recognised three-year degree", "nonzero mah mba cet"),
    }[key]
    if key == "DSE" and params.qualification in {"b.sc", "d.voc", "dvoc"}:
        alternative = (
            "The B.Sc. path requires a degree from a UGC- or AIU-recognised university, the published marks threshold, and Mathematics in HSC or equivalent."
            if params.qualification == "b.sc"
            else "The D.Voc. path requires a three-year stream in the same or an allied sector."
        )
        evidence.add("admission_rule", alternative, [citation])
        extra_conditions = (
            ("recognised b.sc degree", "hsc mathematics")
            if params.qualification == "b.sc"
            else ("three-year d.voc", "same or allied sector")
        )
    applicable_aggregate = (
        params.qualification == "hsc"
        and re.search(
            r"(?:qualifying.subject|hsc).{0,25}aggregate|aggregate.{0,15}hsc", query, re.I
        )
        if key in {"FY", "FY_AI"}
        else params.qualification in {"diploma", "b.sc"}
        if key == "DSE"
        else params.qualification == "bachelor"
    )
    valid_aggregate = (
        applicable_aggregate
        and params.measure == "percentage"
        and params.merit is not None
        and 0 <= params.merit <= 100
    )
    if valid_aggregate:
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
    if PROFILE_FIELD.search(query):
        conditions = {
            label: declared_condition(query, label)
            for label in ("indian citizenship", *extra_conditions)
        }
        concession_verified = declared_condition(query, "maharashtra concession verified")
        conditions["qualifying marks"] = (
            params.merit >= standard or (params.merit >= concession and concession_verified is True)
            if valid_aggregate
            and (
                params.merit >= standard
                or params.merit < concession
                or concession_verified is not None
            )
            else None
        )
        if key == "DSE" and params.qualification in {"d.voc", "dvoc"}:
            conditions.pop("qualifying marks")
        if key == "MBA" and params.candidature == "All India":
            conditions.pop("nonzero mah mba cet")
            conditions["eligible mba entrance score"] = declared_condition(
                query, "eligible mba entrance score"
            )
        add_assessment(evidence, "eligibility_component", conditions, citation)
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
    labels = {
        "A": ("required examinations in maharashtra", "maharashtra domicile or birth"),
        "B": ("outside type a", "candidate or parent maharashtra domicile certificate"),
        "C": (
            "outside types a and b",
            "parent central government or undertaking employee",
            "parent reported to maharashtra posting before cap deadline",
        ),
        "D": (
            "outside types a b and c",
            "parent maharashtra government or undertaking employee or retiree",
        ),
        "E": ("applicable border-area examinations and residency", "marathi mother tongue"),
        "All India": ("indian citizenship",),
    }[params.candidature]
    add_assessment(
        evidence,
        "candidature_rule",
        {label: declared_condition(query, label) for label in labels},
        cite,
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


def maintenance_amount(group, hosteller, months):
    rates = {"I": (550, 1200), "II": (530, 820), "III": (300, 570), "IV": (230, 380)}
    if group not in rates or months not in range(1, 11):
        return None
    return Decimal(rates[group][hosteller]) * months


def additional_scholarship(service, evidence, params, query):
    if params.year != "2025-26" or params.scheme not in {"Panjabrao", "Post-Matric SC"}:
        return False
    hostel_scheme = params.scheme == "Panjabrao"
    version = PANJABRAO_VERSION if hostel_scheme else SC_VERSION
    notice = source_passage(
        service,
        evidence,
        "scholarship",
        version,
        "MahaDBT portal fresh applications Academic Year 2025-26",
        "Academic Year 2025-26",
        section="Notice",
    )
    marker = "not be more than 8 Lakhs" if hostel_scheme else "2,50,000"
    rules = source_passage(
        service,
        evidence,
        "scholarship",
        version,
        marker + " eligibility",
        marker,
        section="Eligibility",
    )
    marker = "Subsistence Allowance" if hostel_scheme else "max 10 months"
    benefits = source_passage(
        service, evidence, "scholarship", version, marker, marker, section="Benefits"
    )
    if not (notice and rules and benefits):
        return False
    conditions = {
        "income within threshold": None
        if params.income is None
        else params.income <= (800000 if hostel_scheme else 250000),
        "maharashtra residence": declared_condition(query, "maharashtra residence"),
    }
    if hostel_scheme:
        conditions.update(
            {
                "eligible technical course": declared_condition(query, "eligible technical course"),
                "cap admission": True
                if params.route in {"CAP", "DSE CAP"}
                else False
                if params.route
                else None,
                "general or sebc category": params.category in {"OPEN", "SEBC"}
                if params.category
                else None,
                "hosteller": declared_condition(query, "hosteller"),
                "indian citizenship": declared_condition(query, "indian citizenship"),
                "eligible family attendance and gap conditions": declared_condition(
                    query, "eligible family attendance and gap conditions"
                ),
            }
        )
        statement = "The archived technical-education Panjabrao allowance checks Indian nationality, Maharashtra domicile, an eligible CAP technical course, General or SEBC admission, and family income up to ₹8 lakh. Verify the hostel proof and conditions for family beneficiaries, attendance and course gaps."
        benefit = "Published food, residence and subsistence allowance totals are ₹60,000, ₹51,000, ₹43,000 or ₹38,000 depending on study location. Pune is listed in the ₹60,000 location band."
    else:
        conditions.update(
            {
                "scheduled caste or navbouddha": True
                if params.category == "SC"
                else declared_condition(query, "scheduled caste or navbouddha"),
                "passed ssc or equivalent": declared_condition(query, "passed ssc or equivalent"),
                "eligible study progression": declared_condition(
                    query, "eligible study progression"
                ),
            }
        )
        statement = "The archived Government of India Post-Matric Scholarship requires Scheduled Caste or Navbouddha status, Maharashtra residence, passed SSC or equivalent, and parental or guardian income up to ₹2,50,000. Continuation depends on the published study progression conditions."
        benefit = "Eligible students can receive covered mandatory fees and a group-based maintenance allowance. The published hosteller and day-scholar monthly rates apply for up to ten months."
    evidence.add("scholarship_rule", statement, [rules, notice])
    evidence.add("scholarship_benefits", benefit, [benefits])
    add_assessment(evidence, "scholarship_assessment", conditions, rules)
    example = re.search(
        r"\b(?:hypothetical|example) group (IV|III|II|I) (hosteller|day scholar) (\d{1,2}) months?\b",
        query,
        re.I,
    )
    if not hostel_scheme and example:
        result = maintenance_amount(
            example[1].upper(), example[2].lower() == "hosteller", int(example[3])
        )
        if result is not None:
            evidence.add(
                "scholarship_example",
                f"The example maintenance allowance is ₹{result:.2f}.",
                [benefits],
                {"INR": f"{result:.2f}", "estimate": "maintenance_example"},
            )
    evidence.limits.append(
        "Current-cycle terms and any actual award need official confirmation. No award is deducted from payable fees."
    )
    return True


def rajarshi_guidance(service, evidence, params, query):
    if (
        params.scheme != "Rajarshi"
        or params.category not in {None, "EBC", "EWS"}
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
            {"INR": f"{amount:.2f}", "estimate": "hypothetical_reimbursement"},
        )
    if (
        not example
        and group
        and params.programme
        and outcome != "not_satisfied"
        and re.search(r"reimburs|benefit|award", query, re.I)
    ):
        tuition = service.facts(
            evidence,
            "approved_fee",
            academic_year=params.year,
            programme=params.programme,
            fee_type="tuition",
        )
        if len(tuition) == 1:
            amount = reimbursement(
                tuition[0].record["amount"], "0", "1" if group[1].casefold() == "female" else "0.5"
            )
            evidence.add(
                "scholarship_example",
                f"Estimated tuition component only: ₹{amount:.2f} if approved. The exam fee component is unavailable for this estimate.",
                [benefits, tuition[0]],
                {"estimate": "tuition_only", "INR": f"{amount:.2f}"},
            )
    evidence.limits.append(
        "The official application is linked from the cited MahaDBT scheme. Confirm the application window, individual eligibility, approval and actual payable fees separately."
    )
    return True

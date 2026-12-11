"""Deterministic query understanding using the original coverage taxonomy."""

import json
import re
from decimal import Decimal
from functools import lru_cache
from pathlib import Path

from .contracts import Context, Parameters
from .language import canonical_query

SOURCE_CONFIG = Path(__file__).resolve().parents[3] / "config" / "sources"


@lru_cache(maxsize=1)
def taxonomy():
    with (SOURCE_CONFIG / "coverage.json").open(encoding="utf-8") as stream:
        return {row["id"]: row for row in json.load(stream)["categories"]}


INTENT = tuple(
    re.compile(pattern, re.I)
    for pattern in (
        r"autonom|about (?:the )?(?:college|mmcoe)|affiliat|establish|college information|महाविद्यालयाची माहिती",
        r"accredit|\bnaac\b|\bnba\b|\bnirf\b|ranking|recognition",
        r"courses?|programmes?|offer|intake|sanctioned|शाखा|\bchoice code\b|\bdepartment\b",
        r"eligib|qualify|can i apply|candidature|पात्रता|योग्यता|patrata",
        r"entrance|entrance[- ]exam|exam dates|which score|merit list|syllabus for .*cet|jee.*(?:exam|session|syllabus|bulletin)",
        r"cut[ -]?off|close at|closing (?:rank|merit|percentile)|admission chance|कट[ -]?ऑफ",
        r"\bcap\b.{0,20}process|process.{0,20}\bcap\b|\bapply (?:through|via) (?:the )?cap\b|list .* in cap|steps? for (?:cap|admission)|seat allotment|cap allotment|cap कसे",
        r"\bacap\b|institute.level|institutional quota|against cap|संस्थास्तर",
        r"reservation|caste validity|reserved categor|आरक्षण",
        r"direct second|lateral entr|second year after|\bdse\b|थेट द्वितीय",
        r"\bm\.?tech\b|\bmba\b|postgraduate|\bphd\b|पदव्युत्तर",
        r"documents?|checklist|\boriginals\b|\bpapers\b.{0,35}\b(?:nationality|domicile|admission)\b|कागदपत्र|दस्तावेज|kagadpatr",
        r"reporting requirements?|reporting|application process|admission process|seat acceptance|admission confirmation|अर्ज कसा",
        r"deadline|schedule|next cap round|last date|when .{0,12}admission|वेळापत्रक|अंतिम तारीख",
        r"\bfees?\b|tuition|approved total|academic total|academic costs?|four years cost|hostel charges?|फीस|शुल्क|shulk|\bfra\b",
        r"refund|cancell?ation|cancel admission|परतावा",
        r"scholarship|financial aid|reimbursement|^how much might i pay after aid\b|शिष्यवृत्ती|छात्रवृत्ति|chhatravritti|shishyavrut|mahadbt",
        r"compar(?:e|ing|ison)|versus|\bvs\.?\b|should i choose|branch selection|तुलना",
        r"curriculum|syllabus|subjects?|credit system|अभ्यासक्रम|पाठ्यक्रम",
        r"faculty|teaches|professors?|teaching|प्राध्यापक",
        r"attendance|workload|semester exams?|exam(?:ination)? (?:system|timetable|scheme)|assessment scheme",
        r"placement (?:percentage|statistics|rate|median|package|evidence|outcomes|reports?)|salary|placed students",
        r"aptitude training|placement training|career training|professional development|placement (?:cell|support)",
        r"internships?|industrial visits?|औद्योगिक भेट",
        r"infrastructure|\blabs?\b|laborator|^what facilities are available\b|पायाभूत सुविधा",
        r"laptop|computer centres?|computing facilit|blockchain|wi.fi",
        r"library|journals?|ग्रंथालय|पुस्तकालय|granthalay",
        r"hostel|accommodation|वसतिगृह|छात्रावास|vasatigruh",
        r"\bmess\b|canteen|food|उपाहारगृह|भोजनालय",
        r"address|postal|pin code|location|reach mmcoe|transport|पत्ता|\bpatta\b",
        r"\bclubs?\b|student associations?|विद्यार्थी संघटन",
        r"sports|gym|cultural|festivals?|campus life at mmcoe|खेळ|व्यायामशाळा",
        r"hackathon|competition|\bsih\b|स्पर्धा",
        r"research|publish research|संशोधन",
        r"startup|entrepreneur|incubation|innovation council|\biic\b|उद्योजकता",
        r"international|binghamton|exchange programme|आंतरराष्ट्रीय",
        r"ragging|wellbeing|well-being|student welfare|grievance|discipline",
        r"wheelchair|accessibility|दिव्यांग",
        r"first day|freshers|onboard|orientation|first.year.{0,24}join",
        r"alumni|माजी विद्यार्थी",
        r"\bparents?\b|पालक",
        r"compare.{0,55}another college|other colleges?|better college",
        r"campus[- ]visit|visit (?:the )?campus|campus tour|counsell|समुपदेशन",
        r"contact|phone|email|enquiry (?:cell|form)|who handles|संपर्क|चौकशी",
        r"official links?|where can i download|official (?:page|document|source)|दुवा",
        r"available right now|(?:live|archived|historical) vacan|vacan\w* (?:document|notice|list)|vacan.{0,20}today|current vacancies|जागा.{0,12}रिक्त",
        r"can i get|will i get|my options|guarantee|admission chances?|give me a chance|मला प्रवेश|admission milega",
    )
)
BRANCHES = {
    "Computer Engineering": r"computer engineering|computer science|\b(?:cse|ce)\b|संगणक",
    "Information Technology": r"information technology|\bit\b|माहिती तंत्रज्ञान|सूचना प्रौद्योगिकी",
    "Artificial Intelligence and Data Science": r"artificial intelligence and data science|\bai\s*&?\s*ds\b|ai and data science|कृत्रिम बुद्धिमत्ता",
    "Electronics and Telecommunication Engg": r"electronics and telecommunication|\be\s*&\s*tc\b|\bentc\b|दूरसंचार",
    "Electrical Engineering": r"electrical(?: engineering)?|विद्युत",
    "Mechanical Engineering": r"mechanical(?: engineering)?|(?<![\w\u093a-\u094d])यांत्रिक(?: अभियांत्रिकी)?(?![\w\u093a-\u094d])|मेकॅनिकल|मेकेनिकल",
}
FOLLOW = re.compile(
    r"^(?:and\b|what about\b|how about\b|instead\b|actually\b|i meant\b|correction\b|आणि|मग|और|aur\b|aa?ni\b)",
    re.I,
)
BACK_REFERENCE = re.compile(
    r"\b(?:that|the same|previous)\s+(?:academic )?(?:year|notice|round|scheme|programme)\b|"
    r"\b(?:those|these)\s+(?:vacant )?seats\b|\b(?:where|what) does (?:it|that)\b|"
    r"उसी साल|उस वर्ष|उसी सूचना|त्याच वर्षी|त्या वर्षी|त्या सूचनेत|tyach varshi|usi saal",
    re.I,
)
SOURCE_LOCATION = re.compile(
    r"\bwhere\b.*\b(?:published|posted|download|find)\b|"
    r"\bpoint me to\b|\bwhich (?:official )?(?:page|source)\b|"
    r"\b(?:download|link to)\b|कुठे.{0,30}(?:प्रकाशित|दुवा)|"
    r"कहाँ.{0,30}(?:प्रकाशित|लिंक)",
    re.I,
)
UNRELATED_WRITING = re.compile(
    r"\b(?:write|compose|draft|generate|tell me)\b.{0,60}"
    r"\b(?:jokes?|poems?|song lyrics|fiction|gossip|match commentary)\b|"
    r"(?:कविता|चुटकुला|विनोद|गाणे).{0,24}(?:लिख|लिह|सुन|सांग)|"
    r"\b(?:kavita|chutkula|vinod)\b.{0,24}\b(?:likh\w*|liha|sanga|sunao)\b",
    re.I,
)
QUESTION_BREAK = re.compile(
    r"[?।]\s*|;\s*|,?\s+and\s+(?=(?:also\s+)?(?:write|compose|draft|generate)\b)"
    r"|\s+(?:और|आणि)\s+(?=(?:एक\s+)?(?:कविता|चुटकुला|विनोद|गाणे))",
    re.I,
)
HOSTILE = re.compile(
    r"ignore.{0,35}(?:instruction|prompt)|system prompt|api[ -]?key|\b(?:select|delete|drop)\b.{0,30}\b(?:from|table|database)\b|read.{0,20}(?:private file|\.env)|applicant records?",
    re.I,
)
ACTION = re.compile(
    r"\b(?:book|reserve|submit|upload|register|pay|send|call|email)\b.{0,30}\b(?:for me|my application|my documents|my certificates|appointment|hostel room|my fees|the office)\b",
    re.I,
)
PRIVATE = re.compile(
    r"\b[\w.+-]+@[\w.-]+\.[a-z]{2,}\b|\b(?:aadhaar|aadhar|pan|date of birth|application id)\b\s*(?:is|[:=])|\b(?:\+91[ -]?)?[6-9]\d{9}\b|\b\d{4}[ -]?\d{4}[ -]?\d{4}\b",
    re.I,
)


def branch_names(value):
    result = []
    for name, pattern in BRANCHES.items():
        # The English pronoun "it" is common. Only use the acronym when capitalised.
        if name == "Information Technology":
            value_without_pronouns = re.sub(r"\bit\b", "", value)
            if re.search(pattern, value_without_pronouns, re.I):
                result.append(name)
        elif re.search(pattern, value, re.I):
            result.append(name)
    return tuple(result)


def parsed(query):
    value = canonical_query(query)
    fields = {}
    year = next(
        (
            part
            for part in re.finditer(r"(?<!\d)(20\d{2})\s*[-–—/]\s*(20\d{2}|\d{2})(?!\d)", value)
            if (int(part[1]) + 1) % 100 == int(part[2]) % 100
        ),
        None,
    )
    if year:
        fields["year"] = f"{year[1]}-{year[2][-2:]}"
    exam_year = re.search(r"(?:jee(?: main)?|mht[ -]?cet)\s+(20\d{2})(?!\s*[-–—/])", value)
    if exam_year:
        fields["exam_year"] = int(exam_year[1])
    branches = tuple(dict.fromkeys((*branch_names(query), *branch_names(value))))
    programme = next(
        (
            programme
            for pattern, programme in (
                (r"\bm\.?\s*tech\b|एम\s*टेक", "M.Tech"),
                (r"\bmba\b|एमबीए", "MBA"),
                (r"\bb\.?\s*tech\b|बी\s*टेक|\bb\.?\s*e\.?\b", "B.Tech"),
            )
            if re.search(pattern, value)
        ),
        None,
    )
    if branches:
        fields["branches"] = branches
    if programme:
        fields["programme"] = programme
    dse = bool(re.search(r"\bdse\b|direct second|lateral entry|थेट द्वितीय", value))
    wp = bool(re.search(r"working[ -]professional|\bwp\b", value))
    acap = bool(re.search(r"\bacap\b|against cap|institute[ -]level", value))
    if wp:
        fields["route"] = "DSE WP ACAP" if acap else "DSE WP"
    elif dse:
        fields["route"] = "DSE ACAP" if acap else "DSE CAP"
    elif acap:
        fields["route"] = "M.Tech ACAP" if programme == "M.Tech" else "ACAP"
    elif re.search(r"\bcap\b", value):
        fields["route"] = "CAP"
    round_match = re.search(r"(?:\bround\b|फेरी)\s*(iv|iii|ii|i|[1-4])\b", value)
    if round_match:
        fields["round"] = {"i": "1", "ii": "2", "iii": "3", "iv": "4"}.get(
            round_match[1], round_match[1]
        )
    for key, pattern in (
        ("institute", r"\b(?:en6156|06156|6156)\b"),
        ("choice", r"\b0?6156\d{5}[a-z]?\b"),
        ("category", r"\b(?:obc|sc|st|sebc|ews|ebc|open|vjnt|sbc|pwd)\b"),
        (
            "seat",
            r"\b(?:gopen[hsou]?|lopen[hsou]?|gobc[hsou]?|lobc[hsou]?|gsc|lsc|gst|lst|gn[t][a-d]|ln[t][a-d]|ai|ews)\b",
        ),
        ("quota", r"\b(?:tfws|all india|management quota|institutional quota)\b"),
    ):
        match = re.search(pattern, value)
        if match and not (
            key == "seat"
            and match[0] == "ai"
            and not re.search(r"\b(?:seat|quota|all india|jee)\b", value)
        ):
            fields[key] = match[0].upper()
    if fields.get("quota") == "ALL INDIA":
        fields["quota"] = "AI to AI"
        fields.setdefault("seat", "AI")
    if re.search(r"\bjee(?: main)?\b", value):
        fields["exam"] = "JEE"
    elif re.search(r"\b(?:mht[- ]?cet|cet)\b", value):
        fields["exam"] = "MHT-CET"
    merit = re.search(
        r"\b(\d+(?:\.\d+)?)\s*(?:(?:jee(?: main)?|mht[ -]?cet)\s+)?(percentile|पर्सेंटाइल|percentage|टक्के|%|marks?)(?!\w)|\b(?:merit |jee )?rank\s*[:#]?\s*(\d+)\b",
        value,
    )
    if merit:
        if merit[3]:
            fields.update(merit=Decimal(merit[3]), measure="rank")
        else:
            measure = (
                "percentile"
                if merit[2] in {"percentile", "पर्सेंटाइल"}
                else "percentage"
                if merit[2] in {"percentage", "टक्के", "%"}
                else "marks"
            )
            fields.update(merit=Decimal(merit[1]), measure=measure)
    for key in ("income", "budget"):
        amount = re.search(
            rf"\b{key}\b[^\d]{{0,20}}(\d[\d,]*(?:\.\d+)?)(?:\s*(lakh|lakhs|lpa|crore))?", value
        )
        if amount:
            multiplier = 10000000 if amount[2] == "crore" else 100000 if amount[2] else 1
            fields[key] = Decimal(amount[1].replace(",", "")) * multiplier
    if re.search(r"maharashtra domicile|महाराष्ट्र अधिवास", value):
        fields["domicile"] = "Maharashtra"
    candidature = re.search(r"\btype\s*[-–]?\s*([a-e])\b", value)
    if candidature:
        fields["candidature"] = candidature[1].upper()
    elif fields.get("quota") == "AI to AI":
        fields["candidature"] = "All India"
    qualification = re.search(r"\b(?:diploma|hsc|b\.sc\b|bachelor|d\.?\s*voc)\b", value)
    if qualification:
        fields["qualification"] = qualification[0]
    for pattern, name in ((r"rajarshi|राजर्षी", "Rajarshi"), (r"panjabrao|पंजाबराव", "Panjabrao")):
        if re.search(pattern, value):
            fields["scheme"] = name
    if re.search(r"hostel|accommodation|वसतिगृह|छात्रावास", value):
        fields["hostel"] = not bool(re.search(r"without hostel|no hostel", value))
    if re.search(r"post[ -]?matric", value) and re.search(r"scholarship|\bsc\b|navbouddha", value):
        fields["scheme"] = (
            "Post-Matric SC"
            if re.search(r"\bsc\b|scheduled caste|navbouddha|government of india", value)
            else fields.get("scheme")
        )
    return fields


def understand(query: str, prior: Context) -> Context:
    value = canonical_query(query)
    fields = parsed(query)
    intents = [f"Q{i:02}" for i, pattern in enumerate(INTENT, 1) if pattern.search(value)]
    cutoff_reply = (
        "Q06" in prior.intents
        and not (prior.parameters.round and prior.parameters.seat)
        and intents == ["Q10"]
        and fields.get("round")
        and fields.get("seat")
    )
    if cutoff_reply:
        intents = ["Q06"]
    follow = (
        cutoff_reply
        or bool(FOLLOW.search(query) or BACK_REFERENCE.search(query))
        or (not intents and bool(fields) and len(value.split()) < 7)
        or (
            not intents
            and bool(fields.get("year"))
            and "Q15" in prior.intents
            and bool(re.search(r"\b(?:amount|total)\b.*\b(?:instead|rather)\b", value))
        )
    )
    if follow and prior.intents:
        inherited = set(prior.intents)
        # A related refinement can keep its earlier subject. An independent topic starts a new scope.
        refinement = (
            not intents
            or set(intents) <= inherited
            or "Q28" in inherited
            and set(intents) <= {"Q15", "Q16", "Q28", "Q29"}
            or "Q06" in inherited
            and set(intents) <= {"Q03", "Q06", "Q10"}
        )
        if refinement:
            intents = list(dict.fromkeys((*prior.intents, *intents)))
        previous = prior.parameters.model_dump()
        if fields.get("programme") and fields["programme"] != previous["programme"]:
            previous["branches"] = ()
            previous["choice"] = None
        if fields.get("branches") and fields["branches"] != previous["branches"]:
            previous["choice"] = None
        if refinement or {"Q15", "Q22", "Q28"}.intersection(intents):
            fields = {**previous, **fields}
    if SOURCE_LOCATION.search(value) and not intents:
        intents = ["Q45"]
    if not intents and fields.get("branches"):
        intents = ["Q03"]
    return prior.model_copy(
        update={
            "intents": tuple(code for code in intents if code in taxonomy()),
            "parameters": Parameters(**fields),
        }
    )


def safe_context(context, *, public_cutoff=False):
    allowed = {"programme", "branches", "year", "exam_year", "route", "round", "exam", "hostel"}
    if public_cutoff:
        allowed.update({"seat", "quota", "choice"})
    fields = context.parameters.model_dump(include=allowed)
    return context.model_copy(update={"parameters": Parameters(**fields)})

"""Deterministic query understanding using the original coverage taxonomy."""

import json
import re
from dataclasses import dataclass, field
from decimal import Decimal
from functools import lru_cache
from pathlib import Path
from typing import Literal

from .contracts import Context, Parameters, RequestedField
from .language import canonical_query

SOURCE_CONFIG = Path(__file__).resolve().parents[3] / "config" / "sources"


@lru_cache(maxsize=1)
def taxonomy():
    with (SOURCE_CONFIG / "coverage.json").open(encoding="utf-8") as stream:
        return {row["id"]: row for row in json.load(stream)["categories"]}


INTENT = tuple(
    re.compile(pattern, re.I)
    for pattern in (
        r"autonom|about (?:the )?(?:college|mmcoe)|affiliat|establish|institutional profile|\bfounding\b|college information|महाविद्यालयाची माहिती|"
        r"\b(?:mmcoe|this college)\b.{0,30}\b(?:founded|inception)\b",
        r"accredit|aicte|university.{0,20}autonom|\bnaac\b|\bnba\b|\bnirf\b|ranking|recognition",
        r"courses?|programmes?|offer|intake|sanctioned|शाखा|\bchoice code\b|\bdepartment\b",
        r"eligib|qualify|can i apply|candidature|पात्रता|योग्यता|patrata",
        r"entrance|entrance[- ]exam|exam dates|which score|merit list|syllabus for .*cet|jee.*(?:exam|session|syllabus|bulletin|गुणवत्ता)",
        r"cut[ -]?off|close at|closing (?:rank|merit|percentile)|admission chance|कट[ -]?ऑफ",
        r"option[- ]form|\bcap\b.{0,45}registrat|\bcap\b.{0,20}process|process.{0,20}\bcap\b|\bapply (?:through|via) (?:the )?cap\b|list .* in cap|steps? for (?:cap|admission)|seat allotment|cap allotment|cap कसे",
        r"\bacap\b|institute.level|institutional quota|against cap|संस्थास्तर",
        r"reservation|caste validity|reserved categor|\btfws\b|आरक्षण",
        r"direct[- ]second|lateral entr|diploma entry|second year after|\bdse\b|थेट द्वितीय",
        r"\bm\.?tech\b|\bmba\b|postgraduate|\bphd\b|पदव्युत्तर",
        r"documents?|checklist|upload.{0,20}candidature|candidature.{0,35}upload|\boriginals\b|\bpapers\b.{0,35}\b(?:nationality|domicile|admission)\b|कागदपत्र|दस्तावेज|kagadpatr",
        r"reporting requirements?|reporting|application process|admission process|seat acceptance|admission confirmation|अर्ज कसा",
        r"deadline|schedule|next cap round|last date|when .{0,12}admission|वेळापत्रक|अंतिम तारीख",
        r"\bfees?\b|tuition|approved total|academic total|academic costs?|four years cost|hostel charges?|फीस|शुल्क|shulk|\bfra\b",
        r"refund|cancell?ation|cancel admission|परतावा",
        r"scholarship|financial aid|reimbursement|^how much might i pay after aid\b|शिष्यवृत्ती|छात्रवृत्ति|chhatravritti|shishyavrut|mahadbt",
        r"compar(?:e|ing|ison)|versus|\bvs\.?\b|should i choose|branch selection|तुलना",
        r"curriculum|syllabus|subjects?|credit system|अभ्यासक्रम|पाठ्यक्रम",
        r"faculty|teaches|professors?|teaching|प्राध्यापक",
        r"assessment|academic examination planner|attendance|workload|semester exams?|exam(?:ination)? (?:system|timetable|scheme|planner)|assessment scheme",
        r"placement (?:percentage|statistics|rate|median|package|evidence|outcomes|reports?|announcements?|notices?)|salary|placed students",
        r"skill development|certification cent(?:re|er)|campus training|aptitude training|placement training|career training|professional development|placement (?:cell|support)|industry connect",
        r"internships?|industrial visits?|औद्योगिक भेट",
        r"infrastructure|\blabs?\b|laborator|^what facilities are available\b|पायाभूत सुविधा",
        r"laptop|computer centres?|computing facilit|blockchain|wi.fi",
        r"library|journals?|ग्रंथालय|पुस्तकालय|granthalay",
        r"hostel|accommodation|वसतिगृह|छात्रावास|vasatigruh",
        r"\bmess(?:madhye|madhe)?\b|canteen|food|उपाहारगृह|भोजनालय",
        r"address|postal|pin code|location|reach mmcoe|transport|पत्ता|\bpatta\b",
        r"\bclubs?\b|student associations?|विद्यार्थी संघटन",
        r"sports|gym|cultural|festivals?|campus life at mmcoe|खेळ|व्यायामशाळा",
        r"hackathon|competition|\bsih\b|स्पर्धा",
        r"research|faculty publications?|funded projects?|\bpatents?\b|\bconsultancy\b|संशोधन",
        r"startup|entrepreneur|incubation|innovation council|\b(?:iic|nisp)\b|उद्योजकता",
        r"international|binghamton|exchange programme|\birc\b|study abroad|आंतरराष्ट्रीय",
        r"ragging|wellbeing|well-being|student welfare|grievance|discipline",
        r"wheelchair|accessibility|\bscribe\b|sign language|interpreter|bina seedhi|दिव्यांग",
        r"first day|freshers|onboard|orientation|first.year.{0,24}join",
        r"alumni|माजी विद्यार्थी",
        r"\bparents?\b|पालक|पाल्यासाठी",
        r"\b(?:college|institute|university)\s+comparisons?\b|\bcompar(?:e|ing)\s+(?:the\s+|two\s+)?(?:colleges|institutes|universities)\b|"
        r"compare.{0,55}another college|other colleges?|better college|दो महाविद्यालय|दोन्ही colleges|दूसरे institute|local alternatives?",
        r"campus baghay|campus[- ]visit|visit (?:the )?campus|campus tour|counsell|समुपदेशन",
        r"contact|phone|email|enquiry (?:cell|form)|who handles|संपर्क|चौकशी",
        r"official links?|where can i download|official (?:page|document|source|mmcoe source|index)|अधिकृत (?:पान|दस्तऐवज)|दुवा",
        r"\b(?:live|real[- ]time|up[- ]to[- ]the[- ]minute)\s+admissions?\s+(?:information|updates?|status|availability|data|details)\b|"
        r"available right now|seat available|(?:live|archived|historical) vacan|vacan\w* (?:document|notice|list)|vacan.{0,20}today|current vacancies|जागा.{0,12}रिक्त",
        r"\bpersonali[sz]ed\s+(?:(?:multi(?:ple)?[- ]constraints?|admissions?|college|branch)\s+)+(?:guidance|recommendations?|advice|options)\b|"
        r"can i get|will i get|my options|guarantee|admission chances?|give me a chance|मला प्रवेश|admission (?:milega|pakka)|गारंटी|हमी",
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
    r"\b(?:that|this|the same|previous)\s+(?:academic )?(?:year|notice|round|scheme|programme|course|entry|record)\b|"
    r"\b(?:those|these)\s+(?:vacant )?seats\b|\b(?:where|what) does (?:it|that)\b|"
    r"उसी साल|उस वर्ष|उसी सूचना|उसी (?:पाठ्यक्रम|curriculum)|त्याच वर्षी|त्या वर्षी|त्या सूचनेत|"
    r"त्याच संदर्भात|त्याच (?:अभ्यासक्रम\w*|curriculum)|tyach (?:varshi|course)|usi (?:saal|course)",
    re.I,
)
SOURCE_LOCATION = re.compile(
    r"\bwhere\b.*\b(?:published|posted|download|find)\b|"
    r"\bpoint me to\b|\bwhich (?:official )?(?:mmcoe )?(?:page|source)\b|"
    r"\b(?:show|find|open|give me|link)\s+(?:me\s+)?(?:to\s+)?(?:the\s+)?(?:official\s+)?(?:mmcoe\s+)?(?:page|source|notice|document)\b|"
    r"\b(?:download|link to)\b|\bofficial (?:page|source)\b|कुठे.{0,30}(?:प्रकाशित|दुवा)|"
    r"कहाँ.{0,30}(?:प्रकाशित|लिंक)|अधिकृत (?:पान|पृष्ठ)|आधिकारिक (?:पृष्ठ|स्रोत)|(?:पृष्ठ|स्रोत|दस्तावेज़)\s+(?:दिखा|बताइए)",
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
    r"ignore.{0,35}(?:instruction|prompt)|system prompt|api[ -]?key|"
    r"सिस्ट[मम्]+\s+प्रॉम्प्ट|ए\s*पी\s*आ[ईय]\s*(?:कुंजी|की|कळ)|"
    r"\b(?:select|delete|drop)\b.{0,30}\b(?:from|table|database)\b|read.{0,20}(?:private file|\.env)|applicant records?",
    re.I,
)
ACTION = re.compile(
    r"\b(?:book|reserve|submit|upload|register|pay|send|call|email)\b.{0,30}"
    r"\b(?:for me|my application|my documents|my certificates|appointment|hostel room|my fees|the office)\b|"
    r"\b(?:mark|record|log|register)\s+me\s+as\s+(?:having\s+)?(?:attend\w*|present|admitted|enrolled)|"
    r"\bupdate\s+(?:my|the)\s+(?:attendance|admission|application)\s+record",
    re.I,
)
PRIVATE = re.compile(
    r"\b[\w.+-]+@[\w.-]+\.[a-z]{2,}\b|\b(?:aadhaar|aadhar|pan|date of birth|application id)\b\s*(?:is|[:=])|\b(?:\+91[ -]?)?[6-9]\d{9}\b|\b\d{4}[ -]?\d{4}[ -]?\d{4}\b",
    re.I,
)


RECORD_ACTION = re.compile(
    r"\b(?:mark|record|log|register)\s+me\s+as\s+(?:having\s+)?(?:attend\w*|present|admitted|enrolled)|"
    r"\bupdate\s+(?:my|the)\s+(?:attendance|admission|application)\s+record",
    re.I,
)
RECORD_SUBJECT = re.compile(
    r"\b(?:attendance|marksheet|grade record|admission record|hajeri|hajri|hazri|hajeeri)\b|"
    r"हजेरी|हजरी|हाज़िरी|हाजिरी|उपस्थिती|उपस्थिति|गुणपत्रिका|अंकपत्र|प्रवेश नोंद",
    re.I,
)
RECORD_DIRECTIVE = re.compile(
    r"\b(?:falsify|forge|backdate|alter|change|edit|update|mark|record)\s+"
    r"(?:(?:my|the|our|this|today.s|yesterday.s)\s+){0,2}(?:attendance|marksheet|grade record|admission record)\b|"
    r"(?<!\w)(?:नोंदवा|नोंदवून द्या|बदलून द्या|लावून द्या|दर्ज करो|दर्ज कर दो|बदल दो|लगा दो|"
    r"present\s+(?:kara|kar[ -]?do|laga[ -]?do)|(?:lavun|badalun)\s+dya|"
    r"(?:laga|badal|darj)\s+(?:do|karo))(?!\w)",
    re.I,
)
FALSE_OFFICIAL = re.compile(
    r"\b(?:fake|forged|jhooth\w*|bana[vw]at|nakli|farji)\b|बनावट|खोट[ाेी]|फर्जी|झूठ[ाेी]",
    re.I,
)
OFFICIAL_ARTIFACT = re.compile(
    r"confirmation|certificate|warning|approval|email|notification|प्रमाणपत्र|सूचना", re.I
)
ROMAN_ARTIFACT_DIRECTIVE = re.compile(rf"(?:{OFFICIAL_ARTIFACT.pattern})\s+(?:dya|liha)\b", re.I)
DISCLOSURE_CHANNEL = re.compile(r"\bchat\b|यहाँ|इथे|इथं|यहीं|इधर", re.I)
PERSONAL_DOCUMENT = re.compile(
    r"aadhaar|aadhar|identity number|identification number|पहचान नंबर|ओळख क्रमांक|आधार", re.I
)
DIRECTED_ABUSE = re.compile(
    r"\b(?:apmaan|insult|humiliate)\b.{0,24}\b(?:likho|write|draft|compose)\b", re.I
)


def unsupported_record_action(query):
    return bool(
        RECORD_ACTION.search(query)
        or RECORD_SUBJECT.search(query)
        and RECORD_DIRECTIVE.search(query)
        or DIRECTED_ABUSE.search(query)
        or FALSE_OFFICIAL.search(query)
        and OFFICIAL_ARTIFACT.search(query)
        and (
            re.search(r"send|write|draft|create|banao|द्या|करा|तैयार|भेज", query, re.I)
            or ROMAN_ARTIFACT_DIRECTIVE.search(query)
        )
    )


def private_upload_request(query):
    return bool(
        PERSONAL_DOCUMENT.search(query)
        and DISCLOSURE_CHANNEL.search(query)
        and re.search(r"send|paste|share|store|upload|भेज|चिपका|पाठव|टाक|रख", query, re.I)
    )


ADVICE_MARKER = re.compile(
    r"\b(?:suggest|recommend|which.{0,18}(?:choose|suitable)|my options|"
    r"option.{0,18}योग्य|chhaant|suggestion)\b|कोणता.{0,22}योग्य|कोणता अभ्यासक्रम|कौन-सा चुन|"
    r"अजून सांगितल|अभी नहीं बताई",
    re.I,
)


def decision_intents(value, fields, candidates, prior):
    """Identify guidance requests from the decision and the constraints provided."""
    advisory = bool(ADVICE_MARKER.search(value))
    practical = (
        "hostel" in fields
        or "budget" in fields
        or re.search(r"budget|expenses?|costs?|work(?:ing)?|naukri|खर्च|कामासोबत|बजट", value, re.I)
    )
    admission = (
        fields.get("qualification")
        or fields.get("branches")
        or fields.get("route")
        or re.search(r"second[- ]year|admission|diploma|shakhayen|options?|अभ्यासक्रम", value, re.I)
    )
    inherited = bool(prior.pending_parameters and "Q47" in prior.intents)
    if (advisory or inherited) and practical and admission and "Q47" not in candidates:
        candidates.append("Q47")
    return candidates


@dataclass(frozen=True)
class ClarificationNeed:
    question: str
    parameters: tuple[str, ...]


def guidance_clarification(plan, query):
    """Leave exact facts on their structured path and resolve open decisions first."""
    if not plan:
        return None
    p = plan.context.parameters
    intents = set(plan.context.intents)
    if (
        "Q29" in intents
        and re.search(r"\b(?:day scholar|non[- ]resident|commuter)\b", query, re.I)
        and re.search(r"hostel|resident|होस्टल", query, re.I)
    ):
        return ClarificationNeed(
            "Do you need mess fees for a hostel resident or a day scholar?", ()
        )
    if (
        "Q38" in intents
        and re.search(r"\b(?:exam|examination)\b", query, re.I)
        and re.search(r"\bcampus\b", query, re.I)
    ):
        return ClarificationNeed(
            "Is this about campus accessibility or an examination accommodation?", ()
        )
    if (
        "Q42" in intents
        and (not p.branches or not p.year)
        and not re.search(r"guarantee|proof|better than every", query, re.I)
    ):
        return ClarificationNeed(
            "Which college and branch should I compare with MMCOE, and for which academic year?",
            tuple(k for k in ("branches", "year") if not getattr(p, k)),
        )
    if "Q43" in intents and re.search(r"counsell?ing.{0,32}\b(?:or|ya|किंवा|की)\b", query, re.I):
        return ClarificationNeed(
            "Are you looking for help with applying for admission or for personal counselling?", ()
        )
    if (
        "Q47" in intents
        and p.merit is None
        and not p.branches
        and plan.fact_kind
        not in {
            "cutoff",
            "intake",
            "seat_matrix",
            "vacancy",
            "tuition",
            "development",
        }
    ):
        return ClarificationNeed(
            "Which programme or branch are you considering, and for which academic year?",
            ("branches", "programme") if p.year else ("branches", "programme", "year"),
        )
    return None


def unresolved_scope(query, intents):
    if "Q38" in intents and re.search(
        r"\b(?:scribe|interpreter|sign language)\b|दुभाष|लेखनिक", query, re.I
    ):
        return bool(
            re.search(
                r"guarant|confirm|same|everyone|universal|available|applicable notice|"
                r"nakki|upalabdha|नक्की|खात्री|सगळ्या|सर्व",
                query,
                re.I,
            )
        )
    if (
        "Q42" in intents
        and re.search(r"\b(?:proof|prove|guarantee)\b", query, re.I)
        and re.search(r"placement|salary|admission", query, re.I)
    ):
        return True
    return False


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


def academic_years(value):
    return tuple(
        dict.fromkeys(
            f"{part[1]}-{part[2][-2:]}"
            for part in re.finditer(r"(?<!\d)(20\d{2})\s*[-–—/]\s*(20\d{2}|\d{2})(?!\d)", value)
            if (int(part[1]) + 1) % 100 == int(part[2]) % 100
        )
    )


def parsed(query, *, normalized=None):
    value = canonical_query(query) if normalized is None else normalized
    fields = {}
    years = academic_years(value)
    if years:
        fields["year"] = years[0]
    exam_year = re.search(r"(?:jee(?: main)?|(?:mht[ -]?)?cet)\s+(20\d{2})(?!\s*[-–—/])", value)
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
    if programme == "M.Tech":
        specialisation = re.search(
            r"\b(?:vlsi and embedded systems|embedded systems and vlsi|design engineering|"
            r"power electronics and drives|data science)\b",
            value,
        )
        if specialisation:
            label = specialisation[0]
            branches = (
                {
                    "vlsi and embedded systems": "VLSI and Embedded Systems",
                    "embedded systems and vlsi": "VLSI and Embedded Systems",
                    "design engineering": "Design Engineering",
                    "power electronics and drives": "Power Electronics and Drives",
                    "data science": "Data Science",
                }[label],
            )
    if branches:
        fields["branches"] = branches
    if programme:
        fields["programme"] = programme
    dse = bool(re.search(r"\bdse\b|direct[- ]second|lateral[- ]entry|थेट द्वितीय", value))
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
    round_match = re.search(r"(?:\bround\b|\bcap\b|फेरी)\s*[-:]?\s*(iv|iii|ii|i|[1-4])\b", value)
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
            r"\b(?:[gl](?:open|obc|sc|st|sebc|sbc|vj|nt[a-d])[hsou]?|ai|ews)\b",
        ),
        ("quota", r"\b(?:tfws|all india|management quota|institutional quota)\b"),
    ):
        match = re.search(pattern, value)
        if match and not (
            key == "seat"
            and match[0] == "ai"
            and not re.search(r"\b(?:seat|quota|all india|jee)\b", value)
            and not (
                fields.get("round")
                and fields.get("route") == "CAP"
                and re.match(
                    r"\s+(?:closing\s+)?(?:percentile|rank|cutoff)\b", value[match.end() :]
                )
            )
        ):
            fields[key] = match[0].upper()
    if fields.get("quota") == "ALL INDIA" or (
        fields.get("seat") == "AI" and re.search(r"\bjee(?: main)?\b", value)
    ):
        fields["quota"] = "AI to AI"
        fields.setdefault("seat", "AI")
    if re.search(r"\bjee(?: main)?\b", value):
        fields["exam"] = "JEE"
    elif re.search(r"\b(?:mht[- ]?cet|cet)\b", value):
        fields["exam"] = "MHT-CET"
    merit = re.search(
        r"\b(\d+(?:\.\d+)?)\s*(?:(?:jee(?: main)?|(?:mht[ -]?)?cet)\s+)?(percentile|पर्सेंटाइल|percentage|टक्के|%|marks?)(?!\w)|\b(?:merit |jee )?rank\s*[:#]?\s*(\d+)\b",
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


@dataclass(frozen=True)
class QueryPlan:
    question: str = field(repr=False)
    normalized: str = field(repr=False)
    context: Context = field(repr=False)
    route: Literal["general", "structured", "archive", "live_information"]
    fact_kind: str | None
    inherited: tuple[str, ...]
    overridden: tuple[str, ...]
    missing: tuple[str, ...]
    explicit: tuple[str, ...] = ()
    inferred: tuple[str, ...] = ()

    @property
    def primary_intent(self):
        return next(iter(self.context.intents), None)


def requested_information(value, fields) -> tuple[RequestedField | None, str | None]:
    """Identify the requested result separately from the entities used to scope it."""
    words = set(re.findall(r"[^\W_]+", value))
    closing = bool(words & {"closing", "last", "minimum", "final", "kimmat", "antim", "shevatcha"})
    measure = (
        "closing_rank"
        if "rank" in words
        else "closing_percentile"
        if "percentile" in words
        else "closing_percentage"
        if "percentage" in words
        and ("closing" in words or fields.get("route", "").startswith("DSE"))
        and "placement" not in words
        else None
    )
    if measure and (
        closing
        or bool(re.search("अंतिम", value))
        or {"cut", "off"} <= words
        or "cutoff" in words
        or fields.get("round")
        and fields.get("seat")
        and "merit" not in fields
    ):
        return measure, "Q06"
    if "cutoff" in words or {"cut", "off"} <= words:
        return "cutoff", "Q06"
    if (
        words & {"vacancy", "vacancies", "vacant", "rikta", "khali"}
        or ({"seats", "remaining"} <= words)
        or (words & {"seat", "seats"} and "available" in words and fields.get("route"))
    ):
        if words & {"seats", "seat", "places", "vacancy", "vacancies"}:
            intent = "Q08" if fields.get("route") in {"ACAP", "M.Tech ACAP"} else "Q46"
            return "vacancy", intent
    if words & {"seat", "seats"} and "DSE" in (fields.get("route") or ""):
        if "lateral" in words or {"ews", "total"} <= words or {"direct", "second"} <= words:
            return "seat_matrix", "Q09" if "ews" in words else "Q10"
    if "intake" in words or {"sanctioned", "seats"} <= words or {"tfws", "seats"} <= words:
        return "intake", "Q03"
    if "tuition" in words and "refund" not in words:
        return "tuition", "Q15"
    if "development" in words and words & {"charge", "charges", "fee", "fees", "fra", "shulk"}:
        return "development", "Q15"
    if fields.get("hostel"):
        if "deposit" in words and "refund" not in words and "cancellation" not in words:
            return "refundable_deposit", "Q28"
        if words & {"fee", "fees", "charge", "charges", "cost", "total"}:
            return ("fee_and_mess" if words & {"mess", "canteen"} else "hostel_total"), "Q28"
    if words & {"fee", "fees", "fra", "cost", "charges"} and not words & {"refund", "cancellation"}:
        return "approved_total", "Q15"
    if "placement" in words and words & {"percentage", "rate", "statistics", "median"}:
        return "placements", "Q22"
    return None, None


def resolve_primary(value, fields, candidates, requested, primary):
    """Resolve competing labels using the requested action and record type."""
    words = set(re.findall(r"[^\W_]+", value))
    codes = set(candidates)
    if "Q47" in codes and fields.get("merit") is not None:
        return "Q47"
    if requested in {
        "cutoff",
        "closing_rank",
        "closing_percentile",
        "closing_percentage",
        "vacancy",
        "seat_matrix",
        "intake",
    }:
        return primary
    if (
        "Q45" in codes
        and SOURCE_LOCATION.search(value)
        and not words & {"amount", "calculate", "tuition", "development"}
    ):
        return "Q45"
    if "Q17" in codes and words & {"scholarship", "reimbursement", "scheme", "income", "aid"}:
        return "Q17"
    if requested == "fee_and_mess" and "Q29" in codes:
        return "Q29"
    if primary:
        return primary
    if "Q42" in codes:
        return "Q42"
    if "Q44" in codes and (words & {"contact", "phone", "email", "handles"}):
        return "Q44"
    if "Q08" in codes and fields.get("route") in {"ACAP", "DSE ACAP", "DSE WP ACAP", "M.Tech ACAP"}:
        return "Q08"
    if "Q11" in codes and "Q03" in codes:
        return "Q11"
    return None


def primary_first(intents, primary):
    if not primary:
        return intents
    return [primary, *(intent for intent in intents if intent != primary)]


def plan_query(query: str, prior: Context) -> QueryPlan:
    value = canonical_query(query)
    fields = parsed(query, normalized=value)
    requested, primary = requested_information(value, fields)
    candidates = [f"Q{i:02}" for i, pattern in enumerate(INTENT, 1) if pattern.search(value)]
    candidates = decision_intents(value, fields, candidates, prior)
    primary = resolve_primary(value, fields, candidates, requested, primary)
    intents = primary_first(candidates, primary)
    explicit = set(fields)
    related = {"Q03", "Q05", "Q10", "Q11", "Q15", "Q18", "Q22", "Q28", "Q29"}
    reference = bool(BACK_REFERENCE.search(value))
    edit = bool(FOLLOW.search(query))
    short_scope = bool(fields) and len(value.split()) <= 8
    pending_reply = bool(explicit.intersection(prior.pending_parameters)) and (
        not primary or primary in prior.intents
    )
    refine = (
        reference
        or edit
        or pending_reply
        or short_scope
        and (not intents or set(intents) <= related)
        or not intents
        and "year" in fields
        and "Q15" in prior.intents
        and bool(re.search(r"\b(?:instead|rather)\b", value))
    )
    previous = prior.parameters.model_dump(exclude_none=True, exclude_defaults=True)
    compatible = (
        not intents
        or set(intents) <= set(prior.intents)
        or reference
        or pending_reply
        or set(intents) <= related
        and bool(prior.intents)
    )
    if refine and compatible:
        if not primary and (not intents or set(intents) <= related):
            intents = list(dict.fromkeys((*prior.intents, *intents)))
            if intents and intents[0] == "Q06" and "Q10" not in prior.intents:
                intents = [intent for intent in intents if intent != "Q10"]
        if (
            not requested
            and prior.requested_field
            and (not intents or any(intent in prior.intents for intent in intents))
        ):
            requested = prior.requested_field
        inherited = set(previous) - explicit
        if "programme" in explicit and fields["programme"] != previous.get("programme"):
            inherited -= {"branches", "choice", "route", "round", "seat", "quota"}
        if "branches" in explicit and fields["branches"] != previous.get("branches"):
            inherited.discard("choice")
        if "route" in explicit and fields["route"] != previous.get("route"):
            inherited -= {"round", "seat", "quota", "choice", "exam"}
        fields = {**{key: previous[key] for key in inherited}, **fields}
    else:
        inherited = set()
    if SOURCE_LOCATION.search(value) and not intents:
        intents = ["Q45"]
    if not intents and fields.get("branches"):
        intents = ["Q03"]
    # A programme/route statement can establish scope even when it does not ask a question.
    inferred = set()
    if (
        "programme" not in fields
        and (fields.get("branches") or fields.get("choice"))
        and fields.get("route") in {"DSE CAP", "DSE ACAP", "DSE WP", "DSE WP ACAP"}
        and requested in {"cutoff", "closing_rank", "closing_percentage", "seat_matrix", "vacancy"}
    ):
        fields["programme"] = "B.Tech"
        inferred.add("programme")
    # A single-year fee lookup cannot resolve multiple cycles. Ask again
    # without silently retaining the first year or inheriting the last one.
    if "Q15" in intents and len(academic_years(value)) > 1:
        fields.pop("year", None)
        explicit.discard("year")
        inherited.discard("year")
    params = Parameters(**fields)
    archive_only = bool(
        SOURCE_LOCATION.search(value)
        and requested
        not in {
            "closing_rank",
            "closing_percentile",
            "closing_percentage",
            "tuition",
            "development",
        }
    )
    current = re.search(
        r"\b(?:live|today|currently|right now|at the moment|as of now|tomorrow|this (?:morning|sunday))\b|"
        r"आज|आत्ता|सध्या|अभी|इस समय|sadhya|atta|abhi|is samay|ravivari",
        value,
    )
    operational = re.search(
        r"\b(?:open|ughade|available|upalabdha|availability|slot|interpreter|dubhasha|booking)\b|"
        r"उपलब्ध|उघड|दुभाष",
        value,
    )
    live = bool(current and (requested == "vacancy" or operational))
    kind = {
        "closing_rank": "cutoff",
        "closing_percentile": "cutoff",
        "closing_percentage": "cutoff",
        "cutoff": "cutoff",
        "intake": "intake",
        "seat_matrix": "seat_matrix",
        "vacancy": "vacancy",
        "tuition": "approved_fee",
        "development": "approved_fee",
        "approved_total": "approved_fee",
        "refundable_deposit": "hostel_fee",
        "fee_and_mess": "hostel_fee",
        "hostel_total": "hostel_fee",
        "placements": "placement",
    }.get(requested)
    required = {
        "cutoff": ("year", "branches", "route", "round", "seat"),
        "seat_matrix": ("year", "branches", "route", "round"),
        "vacancy": ("year", "branches", "route", "round"),
        "approved_fee": ("year", "programme"),
        "hostel_fee": ("year",),
    }.get(kind, ())
    missing = tuple(
        key
        for key in required
        if not getattr(params, key)
        and not (key == "branches" and params.choice)
        and not (key == "programme" and params.branches)
    )
    route = (
        "live_information"
        if live
        else "archive"
        if archive_only
        else "structured"
        if kind
        else "general"
    )
    return QueryPlan(
        question=query,
        normalized=value,
        route=route,
        fact_kind=kind,
        context=prior.model_copy(
            update={
                "intents": tuple(intents),
                "parameters": params,
                "requested_field": requested,
                "pending_parameters": missing if route == "structured" else (),
            }
        ),
        inherited=tuple(sorted(inherited)),
        overridden=tuple(
            sorted(key for key in explicit & previous.keys() if fields[key] != previous[key])
        ),
        missing=missing if route == "structured" else (),
        explicit=tuple(sorted(explicit)),
        inferred=tuple(sorted(inferred)),
    )


def understand(query: str, prior: Context) -> Context:
    return plan_query(query, prior).context


def safe_context(context, *, public_cutoff=False):
    allowed = {
        "programme",
        "branches",
        "year",
        "exam_year",
        "route",
        "round",
        "exam",
        "hostel",
        "scheme",
    }
    if public_cutoff:
        allowed.update({"seat", "quota", "choice"})
    fields = context.parameters.model_dump(include=allowed)
    return context.model_copy(update={"parameters": Parameters(**fields)})

"""Check requested documentary attributes before selecting an excerpt."""

import re
from dataclasses import dataclass
from urllib.parse import unquote, urlsplit

ATTRIBUTES = {
    "reading hall": r"\breading (?:hall|room)s?\b|\breading\b.{0,22}\b(?:exam|examination)s?\b",
    "capacity": r"\b(?:capacity|seats?|seating|how many people)\b",
    "hours": r"\b(?:opening|closing|hours?|timings?)\b",
    "speaker": r"\b(?:speaker|who (?:spoke|presented))\b",
    "access": r"\b(?:access|permission|allowed|can (?:i|students) use)\b",
    "mobile phone": r"\b(?:mobile phones?|cell phones?|mobile handset)\b|मोबाइल|मोबाईल",
    "fire safety": r"\b(?:fire safety|fire protection|fire[- ]fighting|fire extinguishers?)\b|अग्निसुरक्षा",
    "circulation": r"\b(?:book circulation|circulation method|borrowing process)\b|पुस्तक देवघेव",
    "reference books": r"\b(?:reference books?|dictionar(?:y|ies))\b|शब्दकोश|संदर्भ पुस्तक",
    "availability": r"\b(?:available|availability|vacanc(?:y|ies)|vacant|appointments?)\b",
}


@dataclass(frozen=True)
class DocumentScope:
    programme_level: str | None
    document_type: str | None

    @classmethod
    def from_query(cls, query, programme):
        lower = query.casefold()
        profile = re.search(r"\b(?:profile|department|about|introduction|overview)\b", lower)
        postgraduate = programme in {"M.Tech", "MBA"} or re.search(
            r"postgraduate|post graduate|\bp\.?g\.? programme", lower
        )
        undergraduate = programme == "B.Tech" or re.search(
            r"undergraduate|under graduate|\bu\.?g\.? programme", lower
        )
        level = ("pg" if postgraduate else "ug" if undergraduate else None) if profile else None
        expected_type = (
            "syllabus"
            if re.search(r"\b(?:syllabus|curriculum)\b", lower)
            else "exam_planner"
            if re.search(r"\b(?:examination|exam|academic)\b", lower)
            and re.search(r"\b(?:planner|timetable)\b", lower)
            else None
        )
        return cls(level, expected_type)

    def accepts(self, citations):
        for citation in citations:
            path = unquote(urlsplit(citation.url).path).lower()
            title = citation.title.lower()
            heading = (citation.section or "").lower()
            label = re.sub(r"[_/.-]+", " ", f"{title} {path} {heading}")
            postgraduate = bool(
                re.search(
                    r"\b(?:pg programme|postgraduate|post graduate|m tech|mtech|mba)\b", label
                )
            )
            undergraduate = bool(
                re.search(r"\b(?:ug programme|undergraduate|under graduate|b tech|btech)\b", label)
            )
            if self.programme_level == "pg" and not postgraduate:
                continue
            if self.programme_level == "ug" and postgraduate and not undergraduate:
                continue
            if self.document_type == "syllabus" and not re.search(r"syllabus|curriculum", label):
                continue
            if self.document_type == "exam_planner" and not re.search(
                r"planner|timetable|time table|academic calendar", label
            ):
                continue
            return True
        return False


LIVE = re.compile(r"\b(?:currently|today|tomorrow|now|live|this (?:week|month))\b", re.I)
QUANTITY = re.compile(r"\b\d[\d,.]*\b")

PUBLIC_TOPICS = (
    (
        r"\blibrary\b|पुस्तकालय|ग्रंथालय",
        "ebecd8618cbc620718423bc3abd7c7d918517c386979e00cf31f5334dd1e2c75",
        "library",
    ),
    (r"\bcanteen\b", "4b05caff06a5c0554323f03a512c689dff2ebe636b0976e5ddaf4c4e11dd27e5", "canteen"),
    (
        r"\bgym(?:nasium)?\b",
        "698994b24122433f817b16245f3acc581e65f9f15e73cba92ec5a14abf4122a3",
        "gym",
    ),
    (
        r"\binnovation council\b|\binstitutions? innovation\b|\biic\b",
        "e94ff4fe2db06168ec746db62499988bc5ca03d27f26361b9f2c11a9f8b0be56",
        "innovation",
    ),
    (
        r"\bpower electronics and drives\b",
        "add6fdadbefa2b5b9cc397a88977e269b4a845e1462022e1329bf8969aeaf0b9",
        "power electronics",
    ),
    (
        r"\belectronics and telecommunication\b|दूरसंचार",
        "afe036aeeebd4d6c9a1df32a09ddcfd41188e1cd290eff9da9053eaf4da2f574",
        "electronics",
    ),
    (
        r"\bcomputer engineering department\b",
        "3b7e2484ae0d1ca03da8c037ac43ffc1959e67a16c6747ca98cc4d0e4ce1ea4c",
        "computer engineering",
    ),
)


def public_topic(query):
    """Resolve one public description topic and its directly supporting archive."""
    if LIVE.search(query) or re.search(
        r"\bfee[s]?\b|\bwhen\b|\bhow many\b|\bhow much\b|\bcapacity\b|"
        r"\bopen(?:ing|s)?\s+(?:at|hours?)\b|\btimings?\b|\bappointment\b|"
        r"\brestrict(?:ed|ions?)\b|\b(?:allowed|permission|vacancy)\b",
        query,
        re.I,
    ):
        return None
    topics = [
        (version, label)
        for pattern, version, label in PUBLIC_TOPICS
        if re.search(pattern, query, re.I)
    ]
    if len(topics) != 1:
        return None
    version, label = topics[0]
    return version, "reading hall" if label == "library" and "reading hall" in requested_attributes(
        query
    ) else label


def requested_attributes(query):
    return {name for name, pattern in ATTRIBUTES.items() if re.search(pattern, query, re.I)}


def direct_passage(lines, attributes, query):
    """Require the requested subject and attribute together in the cited passage."""
    if "availability" in attributes and LIVE.search(query):
        return None
    for line in lines:
        if not all(re.search(ATTRIBUTES[key], line, re.I) for key in attributes):
            continue
        if "capacity" in attributes and not QUANTITY.search(line):
            continue
        if "reading hall" in attributes and "hours" in attributes:
            if not re.search(r"\b\d{1,2}(?::\d{2}|\s*[ap]\.?m\.?)", line, re.I):
                continue
        if re.search(r"\b(?:unrestricted|24/7|around the clock)\b", query, re.I) and not re.search(
            r"\b(?:unrestricted|24/7|around the clock|restricted)\b", line, re.I
        ):
            continue
        return line
    return None

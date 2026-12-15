"""Check requested documentary attributes before selecting an excerpt."""

import re
from dataclasses import dataclass
from enum import IntEnum
from urllib.parse import unquote, urlsplit

ATTRIBUTES = {
    "reading hall": r"\breading (?:hall|room)s?\b|\breading\b.{0,22}\b(?:exam|examination)s?\b",
    "capacity": r"\b(?:capacity|seats?|seating|how many people)\b",
    "hours": r"\b(?:opening|closing|hours?|timings?)\b",
    "speaker": r"\b(?:speaker|who (?:spoke|presented))\b",
    "access": r"\b(?:access|permission|allowed|can (?:i|students) use)\b",
    "mobile phone": r"\b(?:mobile phones?|cell phones?|mobile handset)\b|मोबाइल|मोबाईल",
    "fire safety": r"\b(?:fire safety|fire protection|fire[- ]fighting|fire extinguishers?)\b|अग्निसुरक्षा",
    "circulation": r"\b(?:circulation|issue and return|borrowing process)\b|पुस्तक देवघेव",
    "reference books": r"\b(?:reference books?|dictionar(?:y|ies))\b|शब्दकोश|संदर्भ पुस्तक",
    "qualifying subjects": r"\b(?:compulsory subjects?|technical vocational|qualifying subjects?)\b",
    "availability": r"\b(?:available|availability|vacanc(?:y|ies)|vacant|appointments?)\b",
}

DOCUMENT_KINDS = (
    (
        "funded projects",
        r"funded projects?|research grants?",
        r"funded projects?|research grants?|consultancy",
    ),
    (
        "faculty publications",
        r"faculty publications?|research publications?",
        r"faculty publications?|research publications?",
    ),
    ("patents", r"\bpatents?\b", r"\bpatents?\b"),
    (
        "departmental library",
        r"department(?:al)?.{0,32}library|library.{0,25}department|विभाग.{0,20}(?:ग्रंथालय|पुस्तकालय)",
        r"departmental library",
    ),
    (
        "placement announcements",
        r"placement announcements?|placement notices?",
        r"placement announcements?|placement notices?",
    ),
    ("industry connect partners", r"industry connect partners?", r"industry connect partners?"),
    ("consultancy", r"\bconsultancy\b", r"\bconsultancy\b"),
)

DEPARTMENT_LABELS = {
    "Electronics and Telecommunication Engg": r"e tc|entc|electronics.{0,10}telecommunication",
    "Artificial Intelligence and Data Science": r"ai ds|aids|artificial intelligence",
    "Computer Engineering": r"\bcomputer\b",
    "Electrical Engineering": r"\belectrical\b",
    "Mechanical Engineering": r"\bmechanical\b",
    "Information Technology": r"information technology|\bit\b",
}


@dataclass(frozen=True)
class ArchiveIdentity:
    kind: str
    pattern: str
    department: str | None

    @classmethod
    def from_query(cls, query, branches):
        for kind, trigger, label in DOCUMENT_KINDS:
            if re.search(trigger, query, re.I):
                department = branches[0] if len(branches) == 1 else None
                return cls(kind, label, department)
        return None

    def accepts(self, citation):
        label = re.sub(r"[-_/]+", " ", citation_label(citation))
        department = DEPARTMENT_LABELS.get(self.department)
        return bool(
            re.search(self.pattern, label, re.I)
            and (not department or re.search(department, label, re.I))
        )


@dataclass(frozen=True)
class DocumentScope:
    programme_level: str | None
    document_type: str | None
    study_year: str | None = None
    subject: str | None = None
    issuer: str | None = None
    initial_approval: bool = False
    campus_level: bool = False

    @classmethod
    def from_query(cls, query, programme, branches=()):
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
            else "registration_guide"
            if re.search(r"\b(?:registration|application)\b", lower)
            and re.search(r"\b(?:step by step|manual|guide|steps)\b", lower)
            else "council"
            if re.search(r"\b(?:innovation|entrepreneurship|student)s?\b.{0,40}\bcouncil\b", lower)
            else None
        )
        study_year = (
            next(
                (
                    year
                    for year, pattern in (
                        ("second", r"\b(?:second[- ]year|s\.?y\.?)\b"),
                        ("third", r"\b(?:third[- ]year|t\.?y\.?)\b"),
                        ("final", r"\b(?:final[- ]year|b\.?e\.)\b"),
                    )
                    if re.search(pattern, lower)
                ),
                None,
            )
            if expected_type == "syllabus"
            else None
        )
        subject = branches[0].casefold() if level and len(branches) == 1 else None
        issuer = "university" if re.search(r"\buniversity\b.{0,20}\bletter\b", lower) else None
        initial_approval = bool(
            re.search(r"\b(?:first|initial)\b", lower) and re.search(r"approval|recognition", lower)
        )
        campus_level = (
            expected_type == "exam_planner" and not branches and "department" not in lower
        )
        return cls(
            level, expected_type, study_year, subject, issuer, initial_approval, campus_level
        )

    def accepts(self, citations, *, linked_issuer_record=False):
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
            if self.subject and not (document_terms(self.subject) - {"and"}) <= document_terms(
                label
            ):
                continue
            if self.issuer == "university" and not (
                linked_issuer_record or re.search(r"university|sppu|savitribai", label)
            ):
                continue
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
            if self.document_type == "registration_guide" and not re.search(
                r"guide|manual|registration", label
            ):
                continue
            if self.document_type == "council" and not re.search(r"council|\biic\b", label):
                continue
            year_patterns = {
                "second": r"\b(?:sy|second year)\b",
                "third": r"\b(?:ty|third year)\b",
                "final": r"\b(?:be|final year)\b",
            }
            if self.study_year and not re.search(year_patterns[self.study_year], label):
                continue
            if self.initial_approval and not re.search(r"\b(?:first|initial)\b", label):
                continue
            if self.campus_level and re.search(r"department planner|departmental planner", label):
                continue
            return True
        return False


class Support(IntEnum):
    INCOMPATIBLE = 0
    BACKGROUND = 1
    PARTIAL = 2
    DOCUMENT = 3
    DIRECT = 4
    CONFLICTING = 5


@dataclass(frozen=True)
class VerifiedPassage:
    support: Support
    lines: tuple[str, ...] = ()
    relevance: int = 0


def document_terms(value):
    return set(re.findall(r"[^\W_]{3,}", value.casefold()))


def citation_label(citation):
    path = unquote(urlsplit(citation.url).path)
    return f"{citation.title} {citation.section or ''} {path}"


def named_locator_title(query):
    named = re.search(
        r"\b(?:resource|document|report|file)\s+(?:called|titled|named)\s+(.+)", query, re.I
    )
    return title_key(named[1]) if named else ""


def title_key(value):
    return " ".join(re.findall(r"[^\W_]+", value.casefold()))


def cap_archive_matches(citation, round_number, query):
    label = citation_label(citation)
    if not re.search(r"cut[ -]?off", label, re.I) or not re.search(r"\bcap", label, re.I):
        return False
    if round_number:
        roman = {"1": "i", "2": "ii", "3": "iii", "4": "iv"}[str(round_number)]
        if not re.search(rf"(?:\bround|cap)[ -]*(?:{round_number}|{roman})(?![\di])", label, re.I):
            return False
    if re.search(r"\ball india\b", query, re.I):
        return bool(re.search(r"all india|(?:cap|round)[- _]*[1-4][- _]*ai", label, re.I))
    return True


@dataclass(frozen=True)
class EvidenceRequirement:
    """Constrain entity and material claim terms before ranking an excerpt."""

    identity: str
    search_terms: str
    claim: tuple[str, ...] = ()
    linked_issuer_record: bool = False
    catalogue_relationship: str | None = None

    def accepts(self, citation):
        label = re.sub(r"[-_/]+", " ", citation_label(citation))
        return bool(re.search(self.identity, label, re.I))

    def supported(self, lines):
        if not self.claim:
            return None
        for i, line in enumerate(lines):
            for window in ((line,), tuple(lines[max(0, i - 1) : i + 2])):
                combined = " ".join(window)
                if len(combined) <= 720 and all(re.search(p, combined, re.I) for p in self.claim):
                    return VerifiedPassage(Support.DIRECT, window, 10 + len(self.claim))
        return None


def institutional_requirement(query):
    def has(pattern):
        return bool(re.search(pattern, query, re.I))

    if has(r"\bhostel\b") and has(ATTRIBUTES["fire safety"]):
        return EvidenceRequirement(
            r"\bhostel\b",
            "hostel amenities fire protection system",
            (ATTRIBUTES["fire safety"],),
            catalogue_relationship="hostel_fire_protection",
        )
    if has(r"\b(?:certification|skill development) cent(?:re|er)\b|\bcsdc\b"):
        return EvidenceRequirement(
            r"\bcsdc\b|\b(?:certification|skill development) cent(?:re|er)\b",
            "skill development certification centre CSDC",
        )
    if has(r"affiliation") and has(r"research|phd") and has(r"letter"):
        return EvidenceRequirement(
            r"affiliat",
            "approvals affiliations recognitions PhD research centre",
            (r"(?:phd|doctoral|research).{0,38}affiliation.{0,20}letter",),
            linked_issuer_record=True,
        )
    if has(r"\bcampus training\b") and has(r"\bannouncement\b"):
        return EvidenceRequirement(r"\bcampus training\b", "campus training announcement")
    if has(r"\b(?:founding|founded|inception|established)\b") and has(
        r"\b(?:college|institutional profile|mmcoe)\b"
    ):
        return EvidenceRequirement(
            r"about mmcoe|institutional profile",
            "about MMCOE inception established founding institutional profile",
            (r"(?:inception|founded|established).{0,45}\b(?:19|20)\d{2}\b",),
            catalogue_relationship="college_establishment",
        )
    if has(r"entrepreneur|startup|\bnisp\b") and has(r"students?") and has(r"faculty"):
        return EvidenceRequirement(
            r"\bnisp\b|startup.{0,20}(?:policy|entrepreneurship)",
            "national innovation startup policy student faculty entrepreneurs",
            (
                r"\b(?:students?\s*(?:,|and|&)\s*faculty|faculty\s*(?:,|and|&)\s*students?)\b.{0,35}\bentrepreneur\w*\b",
            ),
            catalogue_relationship="nisp_student_faculty_support",
        )
    if has(r"international relations|\birc\b|study abroad"):
        entity = r"international relations cell|\birc\b"
        for pattern, keywords, claim, relationship in (
            (
                r"masterclass",
                "international academic engagement masterclasses",
                r"\bmaster\s*classes?\b",
                "irc_masterclasses",
            ),
            (
                r"industry projects?",
                "industry innovation industry projects",
                r"\bindustry projects?\b",
                "irc_industry_projects",
            ),
            (
                r"profile (?:building|improvement)|student profile",
                "student readiness profile building",
                r"\bprofile building\b",
                "irc_profile_building",
            ),
        ):
            if has(pattern):
                return EvidenceRequirement(
                    entity,
                    f"international relations cell {keywords}",
                    (claim,),
                    catalogue_relationship=relationship,
                )
    return None


def compatible_academic_year(citation, year):
    """Reject explicit contradictory academic years in a title or filename."""
    filename = unquote(urlsplit(citation.url).path).rsplit("/", 1)[-1]
    for label in (citation.title, filename):
        years = {
            f"{start}-{end}"
            for start, end in re.findall(r"\b(20\d{2})\s*[-–—]\s*(?:20)?(\d{2})\b", label)
            if int(end) == (int(start) + 1) % 100
        }
        if years and year not in years:
            return False
    return citation.academic_year in {None, year}


def verify_passage(row, lines, *, terms, attributes, query, locator, field):
    """Separate locating a source from finding a passage that supports a claim."""
    if not lines or not row.citations:
        return VerifiedPassage(Support.BACKGROUND)
    title_matches = max(
        (len(terms & document_terms(citation_label(cite))) for cite in row.citations), default=0
    )
    if attributes:
        passage = direct_passage(lines, attributes, query)
        if not passage:
            return VerifiedPassage(Support.BACKGROUND)
        rank = len(terms & document_terms(passage))
        if row.verification == "CONFLICTING":
            return VerifiedPassage(Support.CONFLICTING, relevance=rank)
        return VerifiedPassage(Support.DIRECT, (passage,), rank + title_matches)

    if locator and title_matches:
        return VerifiedPassage(
            Support.CONFLICTING if row.verification == "CONFLICTING" else Support.DOCUMENT,
            tuple(lines),
            2 * title_matches,
        )

    # For general descriptive answers retain the matching proposition from the chunk,
    # including adjacent context when it completes a split PDF sentence or list.
    windows = [tuple(lines[i : i + 2]) for i in range(len(lines))]
    predicates = {
        "document_checklist": r"certificate|marksheet|mark sheet|allotment letter|document|required|upload",
        "admission_rule": r"eligible|eligibility|shall|must|require|qualif|admission|candidature",
        "scholarship_rule": r"scheme|eligible|eligibility|benefit|scholarship|tuition|income",
        "fee_notice": r"fee|fra|charges|tuition",
    }
    required = predicates.get(field)
    options = []
    for window in windows:
        text = " ".join(window)
        matches = len(terms & document_terms(text))
        if matches == 0 or (required and not re.search(required, text, re.I)):
            continue
        complete = bool(re.search(r"\w.{15,}", text)) and (
            matches >= 2
            or title_matches >= 1
            or bool(
                re.search(
                    r"\b(?:is|are|has|have|provides?|includes?|offers?|shall|must|required)\b",
                    text,
                    re.I,
                )
            )
        )
        if complete:
            options.append((2 * matches + title_matches, window))
    if not options:
        return VerifiedPassage(Support.PARTIAL if title_matches else Support.BACKGROUND)
    rank, window = max(options, key=lambda item: item[0])
    if row.verification == "CONFLICTING":
        return VerifiedPassage(Support.CONFLICTING, relevance=rank)
    return VerifiedPassage(Support.DIRECT, window, rank)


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
    matched = []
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
        if "circulation" in attributes and re.search(r"\b(?:method|how|process)\b", query, re.I):
            if not re.search(
                r"barcode|bar code|\bbased\b|automat|RFID|\bissued\b|\busing\b", line, re.I
            ):
                continue
        matched.append(line)
    terms = document_terms(query)
    return max(matched, key=lambda line: len(terms & document_terms(line)), default=None)

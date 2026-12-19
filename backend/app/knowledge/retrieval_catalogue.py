"""Rank official versions separately from their archived supporting passages."""

import re
from collections import Counter
from dataclasses import dataclass
from math import log1p
from urllib.parse import unquote, urlsplit

from sqlalchemy import text

from app.chat.language import canonical_query
from app.knowledge.common import search_form

VERSION_LABELS = text("""
    WITH headings AS (
        SELECT e.version_id,
            array_agg(DISTINCT e.section ORDER BY e.section)
                FILTER (WHERE char_length(e.section) BETWEEN 2 AND 160) AS headings,
            count(*) AS passages
        FROM kb_evidence e JOIN kb_chunk c ON c.id=e.chunk_id AND c.active
        WHERE e.active GROUP BY e.version_id
    )
    SELECT v.id, v.document_id, v.title, r.url, r.source_id AS authority,
        v.academic_year, v.examination_year, v.published_on, v.review_status, v.language,
        coalesce(h.passages, 0) AS passages, coalesce(h.headings,'{}') AS headings
    FROM kb_version v JOIN kb_resource r ON r.id=v.resource_id
    LEFT JOIN headings h ON h.version_id=v.id
    WHERE v.active AND v.review_status<>'WITHHELD'
    ORDER BY v.id
""")
TOKEN = re.compile(r"[a-z0-9]+|[\u0900-\u097f]+")
YEAR = re.compile(r"(?<!\d)(20\d{2})\s*[-–—/]\s*(?:20)?(\d{2})(?!\d)")
STOP = frozenset(
    """
    a an are at can could do does for from give has have how i in is it link me of on or page
    please published resource official share show site source tell the to using what when where
    which who will with would you about information called mmcoe college maharashtra government
    https http www edu ac pdf xlsx doc docx xls microsoft word google sheets
    ka ke ki kahan bata bataye batayen jankari jankar mujhe chya cha che chi kuthe aahe ahet te
    sanga adhikrut mahiti baddal tya ya sathi yacha tyacha yache paha ha he baghu
    pour kara dya sampurna
    का के की कहाँ कैसे मिलेगा मिलेंगे बताएं बताइए कृपया मुझे और लिये लिए है हैं जानकारी
    अधिकृत आधिकारिक पृष्ठ या कोणते कोणत्या कुठे कसे आहे आहेत ते सांगा यासाठी पहावे पाहावे
    माहिती मला कृपया नक्की काय त्या ला मधील मधून वर आणि चा ची चे
""".split()
)
ALIAS = (
    (r"\b(?:calender|kalnirnay)\b|दिनदर्शिका|वेळापत्रक|समय\s*सारणी", " calendar timetable "),
    (r"ग्रंथालय|पुस्तकालय|\b(?:granthalay(?:at|a)?|pustakalay)\b", " library "),
    (r"छात्रावास|वसतिगृह|\bvasatigruh\b", " hostel "),
    (r"पत्रक|सूचनापत्र|अधिसूचना", " notice "),
    (r"अभ्यासक्रम|पाठ्यक्रम", " syllabus "),
    (r"शिष्यवृत्ती|छात्रवृत्ति", " scholarship "),
    (r"पात्रता|योग्यता", " eligibility "),
    (r"प्रयोगशाळा|प्रयोगशाला|\bprayogshala\b", " laboratory "),
    (r"नियोजन|नियोजक", " planner "),
    (r"प्रशिक्षण|\bprashikshan\b", " training "),
    (r"नियमावली|नियम|\bniyam\b", " rules "),
    (r"नोंदणी|पंजीकरण", " registration "),
    (r"विद्यार्थी संघटना|छात्र संघ", " student association "),
    (r"\b(?:entc|e\s*tc)\b", " electronics telecommunication "),
    (r"\b(?:ai\s*ds|aids)\b", " artificial intelligence data science "),
)
ALIAS = tuple((re.compile(pattern), replacement) for pattern, replacement in ALIAS)


def words(value):
    label = YEAR.sub(lambda match: f" {match[1]}{match[2]} ", search_form(value))
    for pattern, replacement in ALIAS:
        label = pattern.sub(replacement, label)
    tokens = TOKEN.findall(label)
    return tuple(
        token[:-1]
        if len(token) > 4 and token.endswith("s") and not token.endswith(("ss", "us", "is"))
        else token
        for token in tokens
        if token not in STOP and len(token) > 1
    )


@dataclass(frozen=True)
class RankedVersion:
    id: str
    url: str
    score: float
    label_score: float
    passages: int


class VersionCatalogue:
    def __init__(self, records):
        self.records = records
        self.fields = []
        self.frequency = Counter()
        for row in records:
            parsed = urlsplit(row["url"])
            path = unquote(parsed.path)
            title = words(row["title"])
            url = words(path)
            headings = [words(section) for section in row["headings"]]
            terms = set(title) | set(url)
            self.frequency.update(terms | {token for heading in headings for token in heading})
            self.fields.append((title, url, headings, terms))

    @classmethod
    def load(cls, connection):
        return cls([dict(row) for row in connection.execute(VERSION_LABELS, {}).mappings()])

    def rank(self, query, *, limit=30, sources=(), year=None, semantic=(), eligible=None):
        if not 1 <= limit <= 30:
            raise ValueError("The official version shortlist is bounded at 30")
        text_query = canonical_query(query)
        original = words(query)
        canonical = words(text_query)
        keywords = set(original) | set(canonical)
        n = len(self.records)
        weights = {word: log1p((n + 1) / (1 + self.frequency[word])) for word in keywords}
        query_pairs = set(zip(canonical, canonical[1:])) | set(zip(original, original[1:]))
        highest_semantic = {version: 1 / (1 + rank / 6) for rank, version in enumerate(semantic)}
        ranked = []
        normalizer = sum(weights.values()) or 1
        title_phrases = (" " + " ".join(original) + " ", " " + " ".join(canonical) + " ")
        for row, (title, url, headings, terms) in zip(self.records, self.fields, strict=True):
            if eligible is not None and row["id"] not in eligible:
                continue
            if sources and row["authority"] not in sources:
                continue
            if year and row["academic_year"] and year != row["academic_year"]:
                continue
            overlap = terms & keywords
            title_match = sum(weights[word] for word in overlap)
            coherent = max(
                (
                    sum(weights[word] for word in keywords.intersection(set(field)))
                    for field in headings
                ),
                default=0,
            )
            adjacent = max(
                (
                    sum(
                        min(weights[left], weights[right])
                        for left, right in query_pairs.intersection(zip(field, field[1:]))
                    )
                    for field in (title, url, *headings)
                ),
                default=0,
            )
            title_text = " " + " ".join(title) + " "
            exact = len(title) >= 2 and any(title_text in phrase for phrase in title_phrases)
            exact_bonus = (0.35 + 0.05 * min(8, len(title))) if exact else 0
            score = (title_match + 0.7 * coherent + 0.25 * adjacent) / normalizer + exact_bonus
            if year and row["academic_year"] == year:
                score += 0.10
            score += 0.32 * highest_semantic.get(row["id"], 0)
            if score and (overlap or coherent or row["id"] in highest_semantic):
                ranked.append(
                    RankedVersion(
                        row["id"], row["url"], score, title_match / normalizer, row["passages"]
                    )
                )
        return sorted(ranked, key=lambda row: (-row.score, row.id))[:limit]

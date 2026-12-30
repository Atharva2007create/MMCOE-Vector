"""Private routing for public year headings. Never open a roster or a linked file."""

import re
from time import perf_counter
from urllib.parse import urlsplit

from app.chat.render_language import romanise
from context_nav import LineageNavigator
from edition import cycles
from locator import (
    FACT,
    NAV,
    applicable,
    book,
    fetch,
    official_url,
    verified_rows,
)
from navigator import safe, supported

# Only labels for public activity indexes. Explicit file, personal and admissions
# requests are outside this path. Do not infer a year from the site's crawl date.
ACTIVITY = re.compile(
    r"\b(internships?|industrial visits?|workshops?|guest lectures?|seminars?)\b",
    re.IGNORECASE,
)
YEAR_LABEL = re.compile(
    r"(?:a\.?\s*y\.?|academic year)?\s*[:–-]?\s*20\d\d\s*[-–—]\s*(?:20)?\d\d",
    re.IGNORECASE,
)
FILLER = [
    "where",
    "is",
    "the",
    "official",
    "page",
    "link",
    "published",
    "resource",
    "called",
    "for",
    "in",
    "which",
    "has",
    "show",
    "me",
    "mmcoe",
    "of",
    "please",
    "give",
    "find",
    "का",
    "की",
    "के",
    "लिए",
    "आधिकारिक",
    "पृष्ठ",
    "कहाँ",
    "मिलेगा",
    "मुझे",
    "लिंक",
    "बताइए",
    "कृपया",
    "अधिकृत",
    "पान",
    "कुठे",
    "आहे",
    "ते",
    "सांगा",
    "यासाठी",
    "कोणते",
    "पाहावे",
    "cha",
    "chi",
    "che",
    "adhikrut",
    "adhikrit",
    "kuthe",
    "aahe",
    "te",
    "sanga",
    "ka",
    "kahan",
    "hai",
    "mujhe",
    "bataye",
]


def requested_index(query, p):
    if (
        not p.year
        or cycles(query) != {p.year}
        or p.programme
        or p.route
        or p.round
        or p.seat
        or p.category
        or p.merit is not None
        or not NAV.search(query)
        or FACT.search(query)
        or not safe(query, "https://mmcoe.edu.in/")
    ):
        return None
    terms = {m[1].lower().rstrip("s") for m in ACTIVITY.finditer(query)}
    residual = YEAR_LABEL.sub(" ", ACTIVITY.sub(" ", query))
    if len(terms) != 1 or set(
        re.findall(
            r"[\w\u0900-\u097f]+", residual.lower().replace("।", " ").replace("॥", " ")
        )
    ) - set(FILLER):
        return None
    return terms.pop()


def label_year(line, topic, year):
    hit = ACTIVITY.match(line)
    return bool(
        hit
        and hit[1].lower().rstrip("s") == topic
        and YEAR_LABEL.fullmatch(
            re.sub(r"^\s*in\s+", "", line[hit.end() :], flags=re.IGNORECASE).strip()
        )
        and cycles(line) == {year}
    )


def public_index(entry, topic, p, query):
    if (
        entry.source != "MMCOE"
        or entry.final_url != entry.url
        or not official_url(entry.url, entry.source)
        or entry.status not in {"VERIFIED", "PARTIALLY_VERIFIED", "UNVERIFIED"}
        or entry.academic_year not in {None, p.year}
        or book(entry).rstrip("s") != topic
    ):
        return None
    u = urlsplit(entry.url)
    dep = re.fullmatch(r"/departments/([a-z0-9-]+)/[a-z0-9/-]*[a-z0-9-]+/", u.path)
    if u.scheme != "https" or not dep or u.query or u.fragment:
        return None
    # Undated parent page requires an explicit dated line in the same version.
    # Run programme/branch and domain checks independently of this line's year.
    if applicable(entry, p.model_copy(update={"year": None}), query):
        return None
    return dep[1].replace("-", " ").upper()


def find_indexes(conn, entries, topic, p, query):
    found = {}
    for entry in entries:
        department = public_index(entry, topic, p, query)
        if not department:
            continue
        for r in verified_rows(conn, entry, False):
            c = r.citations[0]
            if (
                c.version != entry.version
                or c.url != entry.url
                or c.resolved_url != entry.url
                or c.source != entry.source
                or c.title != entry.title
                or c.table_no is not None
                or r.verification != entry.status
                or not safe(r.content, c.url)
                or not safe(c.title, c.url)
                or (c.section and not safe(c.section, c.url))
            ):
                continue
            for line in r.content.splitlines():
                line = line.strip()
                if label_year(line, topic, p.year) and supported(r, line):
                    if department in found and found[department][1].id != r.id:
                        return []
                    found[department] = (line, r)
    return sorted(found.items()) if len(found) <= 4 else []


GUIDE = {
    "en": "This lists possible department pages from the archive. Which department do you need?",
    "hi": "ये संग्रह में मिले संभावित विभागीय पृष्ठ हैं। आपको किस विभाग की जानकारी चाहिए?",
    "mr": "ही संग्रहात सापडलेली संभाव्य विभागीय पाने आहेत. तुम्हाला कोणत्या विभागाची माहिती हवी आहे?",
}


class IndexNavigator(LineageNavigator):
    def orchestrate(self, e, p, intents, query, *, plan=None):
        prior = super().orchestrate(e, p, intents, query, plan=plan)
        if (
            not self.index
            or e.blocks
            or e.outages
            or e.conflict
            or self.audit.get("edition_guard")
            or self.audit.get("reason") not in {"no disclosable row", "ambiguous"}
        ):
            return prior
        original = e.original_query or query
        topic = requested_index(original, p)
        if not topic:
            return prior
        entries = {
            a.version: a
            for bucket in self.index.values()
            for _, _, a in bucket
            if book(a).rstrip("s") == topic
        }
        if not 1 <= len(entries) <= 12:
            return prior
        start = perf_counter()
        try:
            found = fetch(
                self.knowledge.engine,
                "department_index",
                lambda conn: find_indexes(conn, entries.values(), topic, p, original),
            )
            if not found:
                return prior
            for department, (line, row) in found:
                if hasattr(self.knowledge, "items"):
                    self.knowledge.items.append(row)
                e.add(
                    "institutional",
                    f"MMCOE / {department} — Official source excerpt: “{line}”",
                    [row],
                )
            self.audit["index_options"] = len(found)

            return [GUIDE["en"]]
        finally:
            if hasattr(self.knowledge, "elapsed"):
                self.knowledge.elapsed += perf_counter() - start

    def answer(self, *args, **kwargs):
        a, ctx = super().answer(*args, **kwargs)
        if self.audit.get("index_options") and a.status == "partially_answered":
            hint = GUIDE[a.answer_language]
            if a.answer_script == "roman" and a.answer_language != "en":
                hint = romanise(hint)
            a = a.model_copy(
                update={"answer": a.answer + "\n" + hint, "clarification": [hint]}
            )
            self.last_answer = a.model_dump(
                mode="json", exclude={"conversation_id", "message_id", "timestamp"}
            )
        return a, ctx

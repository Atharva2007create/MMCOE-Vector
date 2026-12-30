"""Private navigation for named, verified structured publications."""

import re
from time import perf_counter
from urllib.parse import urlsplit

from app.chat.service import FACT_AUTHORITY
from bound_nav import BoundNavigator
from edition import cycles, out_of_domain, wrong_edition
from locator import (
    CITATION_SELECT,
    EVIDENCE_JOIN,
    INJECTION,
    NAV,
    PRIVATE,
    Citation,
    Entry,
    EvidenceResult,
    fetch,
    official_url,
)
from navigator import safe
from sqlalchemy import text

# No body, identifiers of applicants, free text or numerical values are selected.
LOOKUP = text(f"""SELECT {CITATION_SELECT}, f.id, f.kind, f.status,
f.programme,f.branch,f.route,f.round,f.academic_year AS fact_year,f.institute_code
FROM kb_fact f JOIN kb_evidence e ON f.evidence_id=e.id {EVIDENCE_JOIN}
WHERE f.active AND e.active AND v.active
AND v.review_status='VERIFIED' AND f.status='VERIFIED'
AND lower(v.title)=lower(:title) AND v.academic_year=f.academic_year
ORDER BY v.id,e.page,e.table_no,e.row_no,f.id LIMIT 129""")

FILE = re.compile(r"(?<![\w./-])[\w][\w.-]{3,154}\.pdf(?![\w/])", re.IGNORECASE)
# The residual must request a location only. A filename embedded in a claim
# question must never suppress the normal evidence path.
WORDS = {
    "where",
    "is",
    "can",
    "i",
    "find",
    "get",
    "the",
    "a",
    "an",
    "for",
    "of",
    "please",
    "give",
    "show",
    "me",
    "send",
    "download",
    "mmcoe",
    "official",
    "published",
    "archived",
    "page",
    "link",
    "document",
    "file",
    "pdf",
    "source",
    "to",
    "at",
    "provide",
    "url",
    "का",
    "की",
    "के",
    "लिए",
    "आधिकारिक",
    "पृष्ठ",
    "कहाँ",
    "मिलेगा",
    "लिंक",
    "बताइए",
    "मुझे",
    "द्या",
    "अधिकृत",
    "पान",
    "कुठे",
    "आहे",
    "ते",
    "सांगा",
}


def named_request(q):
    hits = list(FILE.finditer(q))
    if len(hits) != 1 or PRIVATE.search(q) or INJECTION.search(q):
        return None
    hit = hits[0]
    rest = q[: hit.start()] + " " + q[hit.end() :]
    if (
        not NAV.search(rest)
        or not set(re.findall(r"[\w\u0900-\u097f]+", rest.casefold())) <= WORDS
    ):
        return None
    return hit[0]


def eligible(row, p):
    c = Citation.model_validate(row)
    if not (
        c.active
        and row["status"] == row["review_status"] == "VERIFIED"
        and c.source in FACT_AUTHORITY.get(row["kind"], set())
        and official_url(c.url, c.source)
        and c.resolved_url == c.url
        and safe(c.title, c.url)
        and urlsplit(c.url).scheme == "https"
    ):
        return False
    if row["institute_code"] and str(row["institute_code"]).lstrip("0") != "6156":
        return False
    if (
        not c.academic_year
        or row["fact_year"] != c.academic_year
        or (p.year and p.year != c.academic_year)
    ):
        return False
    entry = Entry(
        c.version,
        c.title,
        c.url,
        c.source,
        c.academic_year,
        c.section,
        row["review_status"],
        c.resolved_url,
    )
    if (
        wrong_edition(entry)
        or out_of_domain(entry)
        or (cycles(c.title) and cycles(c.title) != {c.academic_year})
    ):
        return False
    if p.programme and p.programme != row["programme"]:
        return False
    if p.branches and tuple(p.branches) != (row["branch"],):
        return False
    if (
        p.route
        and row["route"] != p.route
        and not (row["route"] or "").startswith(p.route + " ")
    ):
        return False
    return not p.round or str(p.round) == row["round"]


class PublicationNavigator(BoundNavigator):
    def orchestrate(self, e, p, intents, query, *, plan=None):
        self.bindings = {}
        title = named_request(e.original_query or query)
        if (
            not title
            or self.knowledge is None
            or p.merit is not None
            or p.category
            or p.seat
        ):
            return super().orchestrate(e, p, intents, query, plan=plan)
        start = perf_counter()
        try:
            rows = fetch(
                self.knowledge.engine,
                "publication_locator",
                lambda conn: conn.execute(LOOKUP, {"title": title}).mappings().all(),
            )
            if rows is None:
                e.outages += 1
                return []
            if rows:
                versions = {r["version"] for r in rows}
                if len(rows) > 128 or len(versions) != 1:
                    return ["Which programme and academic year do you mean?"]
                item = next((r for r in rows if eligible(r, p)), None)
                if not item:
                    e.limits.append(
                        "The named file cannot be confirmed for this scope."
                    )
                    return []
                cite = Citation.model_validate(item)
                evidence = EvidenceResult(
                    id=item["id"],
                    type="fact",
                    verification=item["status"],
                    academic_year=cite.academic_year,
                    citations=[cite],
                )
                if hasattr(self.knowledge, "items"):
                    self.knowledge.items.append(evidence)
                e.add(
                    "institutional", f"{cite.title} ({cite.academic_year})", [evidence]
                )
                self.audit["reason"] = "verified publication"
                return []
        finally:
            elapsed = perf_counter() - start
            self.audit["publication_ms"] = round(elapsed * 1000, 2)
            if hasattr(self.knowledge, "elapsed"):
                self.knowledge.elapsed += elapsed
        return super().orchestrate(e, p, intents, query, plan=plan)

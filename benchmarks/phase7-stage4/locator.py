"""Private archived resource navigation. Public claim answering remains unchanged."""

import re
from collections import defaultdict
from dataclasses import dataclass
from hashlib import sha256
from time import perf_counter
from urllib.parse import unquote, urlsplit

from app.chat.document_support import (
    DEPARTMENT_LABELS,
    DocumentScope,
    compatible_academic_year,
    public_topic,
    title_key,
)
from app.chat.query import academic_years
from app.chat.service import (
    DOC_AUTHORITY,
    INJECTION,
    OTHER_COURSE,
    PRIVATE,
    official_url,
)
from app.knowledge.disclosure import restricted_passage
from app.knowledge.execution import execute_read
from app.knowledge.retrieval import (
    CITATION_SELECT,
    EVIDENCE_JOIN,
    Citation,
    EvidenceResult,
)
from candidate import tokens, window
from paired import rc
from sqlalchemy import text

# Only navigation, never admission decisions, fees or personal guidance.
NAV = re.compile(
    r"\b(?:page|link|website|resource|file|download)\b|पृष्ठ|पान\b|लिंक|दुवा", re.IGNORECASE
)
FACT = re.compile(
    r"\b(?:how much|how many|eligible|payable|currently|today|my|can i|will i|guarantee)\b|किती|कितना|माझ|मेरी",
    re.IGNORECASE,
)
PROGRAMS = (r"\bmba\b", r"\bm\s*tech\b", r"\bb\s*tech\b", r"\bmca\b")
SOURCES = DOC_AUTHORITY["institution"] | DOC_AUTHORITY["admission"]
DIRECTORY = text(f"""SELECT DISTINCT v.id,v.title,r.url,r.source_id,v.academic_year,e.section,v.review_status
FROM kb_evidence e {EVIDENCE_JOIN} WHERE v.active AND e.active AND e.chunk_id IS NOT NULL
AND v.review_status IN ('UNVERIFIED','PARTIALLY_VERIFIED','VERIFIED')
AND r.source_id IN ('MMCOE','MAHA_CET') LIMIT 4097""")
READ = text(f"""SELECT {CITATION_SELECT},c.id,c.body
FROM kb_evidence e JOIN kb_chunk c ON c.id=e.chunk_id {EVIDENCE_JOIN}
WHERE e.active AND c.active AND v.active AND v.id=:version AND r.url=:url
AND v.title=:title AND r.source_id=:source AND v.review_status=:status
AND v.academic_year IS NOT DISTINCT FROM :year
AND (NOT :specific OR e.section IS NOT DISTINCT FROM :heading)
ORDER BY e.page NULLS LAST,e.table_no NULLS LAST,e.row_no NULLS LAST,e.id LIMIT 16""")


def fingerprint(s):
    return sha256(s.encode()).hexdigest()[:16]


@dataclass(frozen=True)
class Entry:
    version: str
    title: str
    url: str
    source: str
    academic_year: str | None
    section: str | None
    status: str


def heading(e):
    return title_key(e.section or "")


def book(e):
    return title_key(re.sub(r"\s+[–—|]\s*MMCOE$", "", e.title, flags=re.IGNORECASE))


def directory(conn):
    rows = conn.execute(DIRECTORY, {}).all()
    if len(rows) > 4096:
        return None
    index = defaultdict(list)
    for r in rows:
        e = Entry(*r)
        if (
            not e.title
            or not official_url(e.url, e.source)
            or not urlsplit(e.url).path.strip("/")
        ):
            continue
        if PRIVATE.search(e.title) or INJECTION.search(e.title):
            continue
        title = book(e)
        if title:
            index[title.split()[0]].append((title, heading(e), e))
    return index


def applicable(e, p, q):
    if e.source not in SOURCES or not official_url(e.url, e.source):
        return "authority"
    if OTHER_COURSE.search(e.title):
        return "course"
    if p.year and not compatible_academic_year(e, p.year):
        return "year"
    path = unquote(urlsplit(e.url).path).casefold()
    dep = re.search(r"/departments/([^/]+)", path)
    label = title_key(e.title + " " + path + " " + (e.section or ""))
    if len(p.branches) > 1:
        return "multiple departments"
    if p.branches:
        pat = DEPARTMENT_LABELS.get(p.branches[0])
        if pat and not re.search(pat, title_key(dep[1]) if dep else label):
            return "department"
    for prog in PROGRAMS:
        if (
            re.search(prog, title_key(p.programme or ""))
            and not re.search(prog, label)
            and any(re.search(other, label) for other in PROGRAMS)
        ):
            return "programme"
    if p.route:
        direct = bool(re.search(r"\bdse\b|direct second|lateral entry", label))
        if direct != p.route.startswith("DSE"):
            return "route"
    if not DocumentScope.from_query(q, p.programme, p.branches).accepts([e]):
        return "scope"
    return None


def match(index, q, p, log):
    norm = " " + title_key(q) + " "
    found = {}
    for term in set(norm.split()):
        for title, section, e in index.get(term, ()):
            if " " + title + " " not in norm:
                continue
            exact = bool(section and " " + section + " " in norm)
            # A named heading within its parent outranks a document whose
            # title happens to be a substring of that heading.
            weight = (
                len(title.split())
                + (len(section.split()) if exact and section != title else 0),
                len(title.split()),
                int(exact),
            )
            old = found.get(e.version)
            if not old or weight > old[0]:
                found[e.version] = (weight, e, exact)
    if not found:
        return None
    best = max(x[0] for x in found.values())
    active = []
    for weight, e, exact in found.values():
        if weight != best:
            continue
        reason = applicable(e, p, q)
        log["matches"][fingerprint(e.version)] = reason or "eligible"
        if not reason:
            active.append((e, exact))
    if any(reason == "year" for reason in log["matches"].values()) and p.year:
        # Undated copies must not win by default over a different cycle.
        active = [
            (e, exact)
            for e, exact in active
            if e.academic_year == p.year or p.year in e.title
        ]
    if len(active) != 1:
        log["reason"] = "ambiguous" if active else "scope"
        return None
    return active[0]


def excerpt(body, url):
    if restricted_passage(body, url) or PRIVATE.search(body) or INJECTION.search(body):
        return ""
    # Give the opening clause and adjacent rows of the named section in document order.
    lines = []
    for line in body.splitlines():
        line = line.strip()
        if not line:
            continue
        if "://" in line:
            if lines:
                break
            continue
        if len(" ".join(lines + [line])) > 680:
            if not lines:
                first = re.split(r"(?<=[.!?])\s+", line, 1)[0]
                if len(first) <= 680:
                    lines.append(first)
            break
        lines.append(line)
    return " ".join(lines)


def preview(row):
    c = row.citations[0]
    body = row.content or ""
    # Never disclose contact lines. For a named navigation request the safe
    # heading is sufficient even when the attached block cannot be released.
    if INJECTION.search(body) or restricted_passage(body, c.url):
        return ""
    if PRIVATE.search(body):
        return (
            c.section
            if c.section
            and c.section in body
            and not PRIVATE.search(c.section)
            and not restricted_passage(c.section, c.url)
            else ""
        )
    return excerpt(body, c.url)


def highlights(rows, query):
    # For a document locator retain separate references for a heading, the
    # introductory prose and the first published table record, if distinct.
    seen = set()
    groups = set()
    remaining = 2100
    # Take strongly matching clauses from the same edition in addition to
    # the section introduction. Never append unrelated neighbouring sections.
    terms = tokens(query)

    def relevance(row):
        return len(terms & tokens(row.content or ""))

    # When multiple distinct clauses tie, do not pick solely by hash or page
    # order. Allow two same-version hits and reserve room for the introduction.
    strongest = max(map(relevance, rows))
    extra = set()
    if strongest > relevance(rows[0]):
        for hit in rows:
            if len(extra) >= 2:
                break
            if relevance(hit) != strongest or PRIVATE.search(hit.content):
                continue
            snippet = window(hit.content, terms, True)
            if (
                not snippet
                or snippet in seen
                or restricted_passage(snippet, hit.citations[0].url)
                or PRIVATE.search(snippet)
            ):
                continue
            if len(snippet) > remaining - len(preview(rows[0])):
                continue
            seen.add(snippet)
            remaining -= len(snippet)
            extra.add(hit.id)
            yield snippet, hit
    for row in rows:
        if len(seen) >= 3:
            break
        if row.id in extra:
            continue
        cite = row.citations[0]
        snippet = preview(row)
        if not snippet or snippet in seen:
            continue
        kind = "table" if cite.table_no is not None else "overview"
        if cite.section and title_key(cite.section) in title_key(snippet):
            kind = "heading"
        if kind in groups or len(snippet) > remaining:
            continue
        seen.add(snippet)
        groups.add(kind)
        remaining -= len(snippet)
        yield snippet, row


def read(conn, e, specific):
    rows = conn.execute(
        READ,
        {
            "version": e.version,
            "title": e.title,
            "url": e.url,
            "source": e.source,
            "status": e.status,
            "year": e.academic_year,
            "specific": specific,
            "heading": e.section,
        },
    )
    result = []
    for r in rows.mappings():
        if INJECTION.search(r["body"]) or restricted_passage(r["body"], e.url):
            continue
        c = Citation.model_validate(r)
        if (
            not c.active
            or not official_url(c.url, c.source)
            or PRIVATE.search(c.section or "")
            or INJECTION.search(c.section or "")
        ):
            continue
        result.append(
            EvidenceResult(
                type="chunk",
                id=r["id"],
                citations=[c],
                content=r["body"],
                academic_year=c.academic_year,
                verification=r["review_status"],
            )
        )
    return [r for r in result if preview(r)]


@dataclass
class Batch:
    results: list | dict
    availability: str


def fetch(engine, method, fn):
    def op(conn):
        rows = fn(conn)
        return (
            Batch(rows, "available" if rows else "no_match")
            if rows is not None
            else Batch([], "service_unavailable")
        )

    result = execute_read(engine, method, op, Batch([], "service_unavailable"))
    return None if result.availability == "service_unavailable" else result.results


class Locator(rc.ProductionTrace):
    index = None

    def answer(self, *args, **kwargs):
        self.audit = {"matches": {}, "reason": "baseline", "ms": 0}
        return super().answer(*args, **kwargs)

    def orchestrate(self, e, p, intents, query, *, plan=None):
        original = e.original_query or query
        if (
            not NAV.search(original)
            # Dedicated published descriptions and contact responses have priority.
            or "Q44" in intents
            or public_topic(query) is not None
            or FACT.search(original)
            or len(academic_years(original)) > 1
            or (plan and plan.fact_kind)
            or p.merit is not None
        ):
            return super().orchestrate(e, p, intents, query, plan=plan)
        start = perf_counter()
        try:
            if self.index is None:
                self.audit["cold"] = True
                self.index = fetch(
                    self.knowledge.engine, "archive_directory", directory
                )
            if self.index is None:
                e.outages += 1
                self.audit["reason"] = "directory outage"
                return []
            self.audit["index_ms"] = round((perf_counter() - start) * 1000, 3)
            selected = match(self.index, original, p, self.audit)
            if selected:
                entry, specific = selected
                self.audit["specific"] = specific
                mark = perf_counter()
                rows = fetch(
                    self.knowledge.engine,
                    "archive_section",
                    lambda conn: read(conn, entry, specific),
                )
                self.audit["read_ms"] = round((perf_counter() - mark) * 1000, 3)
                if rows is None:
                    self.audit["reason"] = "read outage"
                    e.outages += 1
                    return []
                if hasattr(self.knowledge, "items"):
                    self.knowledge.items.extend(rows)
                self.audit.update(
                    selected=fingerprint(entry.version),
                    status=entry.status,
                    rows=len(rows),
                )
                if not rows:
                    self.audit["reason"] = "no disclosable row"
                    return []
                clauses = []
                for body, row in highlights(rows, original):
                    e.add("institutional", f"Official source excerpt: “{body}”", [row])
                    clauses.append(fingerprint(body))
                e.limits.append(
                    "Archived document location only. This excerpt does not verify current admission conditions."
                )
                self.audit.update(reason="archive", clauses=clauses)
                return []
            if self.audit["reason"] == "ambiguous":
                return ["Which department, programme and academic year do you mean?"]
            if self.audit["reason"] == "scope":
                return []
        finally:
            self.audit["ms"] = round(1000 * (perf_counter() - start), 3)
            if hasattr(self.knowledge, "elapsed"):
                self.knowledge.elapsed += self.audit["ms"] / 1000
        return super().orchestrate(e, p, intents, query, plan=plan)

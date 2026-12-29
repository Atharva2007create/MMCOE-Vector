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
DIRECTORY = text(f"""SELECT DISTINCT v.id,v.title,r.url,r.source_id,v.academic_year,e.section,v.review_status,v.final_url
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
    final_url: str | None = None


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


def match(index, q, p, log, alternatives=None, *, corroborate=None):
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
            if e.academic_year == p.year
            or (corroborate(e, p.year) if corroborate else p.year in e.title)
        ]
    if len(active) != 1:
        if alternatives is not None and active:
            alternatives.extend(active)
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
    return safe_results(rows.mappings(), e)


def safe_results(rows, e):
    result = []
    for r in rows:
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


def department_options(options):
    """Only list different, explicitly named department paths for a single title."""
    if not 2 <= len(options) <= 8:
        return []
    labels = {}
    scopes = set()
    for entry, specific in options:
        path = unquote(urlsplit(entry.url).path)
        dept = re.match(r"^/(?:departments|pg-programme)/([a-zA-Z-]{2,50})/", path)
        if not dept or entry.source != "MMCOE":
            return []
        label = dept[1].replace("-", " ").strip().upper()
        if label in labels or not label:
            return []
        labels[label] = (entry, specific)
        scopes.add((book(entry), heading(entry) if specific else ""))
    if len(scopes) != 1:
        return []
    return [
        (
            label
            + (
                " (" + item[0].academic_year + ")"
                if item[0].academic_year
                else " (undated)"
            ),
            item,
        )
        for label, item in sorted(labels.items())
    ]


def distinct_clauses(rows, query):
    """Retain the cited introduction and fill unused space with distinct section cues."""
    parts = list(highlights(rows, query))
    remaining = 2100 - sum(len(s) for s, _ in parts)
    for snippet, row in parts:
        body = row.content
        if (
            row.citations[0].table_no is None
            and not PRIVATE.search(body)
            and not INJECTION.search(body)
            and not restricted_passage(body, row.citations[0].url)
            and not title_key(body).startswith(title_key(snippet)[:45])
        ):
            # When a window starts mid-section, preserve complete opening lines
            # from that same evidence unit. Indicate the skipped span explicitly.
            lines = []
            for line in body.splitlines():
                if not line.strip():
                    continue
                if (
                    "://" in line
                    or len(" ".join(lines + [line])) > min(remaining - 5, 190)
                    or line.strip() in snippet
                ):
                    break
                lines.append(line.strip())
            if lines:
                prefix = " ".join(lines) + " […] "
                snippet = prefix + snippet
                remaining -= len(prefix)
        yield snippet, row
    seen = {row.id for _, row in parts}
    words = [set(title_key(s).split()) for s, _ in parts]
    terms = tokens(query)
    for row in sorted(rows, key=lambda r: -len(terms & tokens(r.content))):
        if len(parts) >= 4 or remaining < 50:
            break
        if row.id in seen:
            continue
        cite = row.citations[0]
        if (
            PRIVATE.search(row.content)
            or restricted_passage(row.content, cite.url)
            or INJECTION.search(row.content)
        ):
            continue
        # Keep table records intact. For prose, use complete introductory lines.
        snippet = preview(row)
        if cite.table_no is None:
            lines = []
            for line in row.content.splitlines():
                if "://" in line or len(" ".join(lines + [line])) > min(remaining, 420):
                    break
                if line.strip():
                    lines.append(line.strip())
            snippet = " ".join(lines)
        keys = set(title_key(snippet).split())
        if (
            len(keys) < 4
            or len(snippet) > remaining
            or any(len(keys & w) >= 0.8 * len(keys) for w in words)
        ):
            continue
        words.append(keys)
        parts.append((snippet, row))
        remaining -= len(snippet)
        yield snippet, row


def compact_preview(row, limit):
    """Use consecutive complete lines within the already cleared preview."""
    body = preview(row)
    if len(body) <= limit:
        return body
    if row.citations[0].table_no is not None:
        return ""
    lines = []
    for line in row.content.splitlines():
        line = line.strip()
        if not line:
            continue
        if line not in body or "://" in line or len(" ".join(lines + [line])) > limit:
            break
        lines.append(line)
    return " ".join(lines)


def verified_rows(conn, entry, specific):
    rows = read(conn, entry, specific)
    # A section that repeats the document title is often just a cover.
    # Descend only into unsectioned table records from the same active edition.
    if specific and heading(entry) == book(entry) and len(rows) < 8:
        ids = {r.id for r in rows}
        rows.extend(
            r
            for r in read(conn, entry, False)
            if r.id not in ids
            and not r.citations[0].section
            and r.citations[0].table_no is not None
        )
    return [
        r
        for r in rows[:16]
        if (
            not r.citations[0].resolved_url
            or official_url(r.citations[0].resolved_url, entry.source)
        )
    ]


def archive_choices(options, year):
    if not year:
        return department_options(options)
    # Same named section on alternate official paths for one explicit cycle.
    if len(options) != 2 or len({e.url for e, _ in options}) != 2:
        return []
    if len({(book(e), heading(e)) for e, _ in options}) != 1:
        return []
    result = []
    for e, specific in options:
        path = urlsplit(e.url).path
        if (
            not specific
            or not heading(e)
            or e.source != "MMCOE"
            or e.academic_year != year
            or not compatible_academic_year(e, year)
            or not re.fullmatch(r"/[a-zA-Z0-9-]{2,45}/?", path)
        ):
            return []
        result.append((year + " " + path, (e, specific)))
    return sorted(result, key=lambda x: x[0])


class Locator(rc.ProductionTrace):
    section_context = False
    expanded = False
    read_section = staticmethod(read)

    resolve = False

    resolve_match = staticmethod(match)
    choices = staticmethod(archive_choices)
    select = staticmethod(distinct_clauses)

    def cite(self, e, label, body, row):
        prefix = f"{label} — " if label else ""
        e.add("institutional", f"{prefix}Official source excerpt: “{body}”", [row])

    option_excerpt = staticmethod(compact_preview)

    def may_list(self, p, options):
        return not (
            p.branches or p.programme or p.route or (p.year and not self.expanded)
        )

    def options(self, e, options, year=None):
        choices = (
            self.choices(options, year)
            if self.expanded
            else department_options(options)
        )
        if not choices:
            return False

        def load(conn):
            return [
                (label, self.read_section(conn, entry, specific))
                for label, (entry, specific) in choices
            ]

        loaded = fetch(self.knowledge.engine, "archive_options", load)
        if loaded is None:
            e.outages += 1
            self.audit["reason"] = "options outage"
            return True
        snippets = []
        limit = 2100 // len(choices)
        for label, rows in loaded:
            if hasattr(self.knowledge, "items"):
                self.knowledge.items.extend(rows)
            if self.expanded:
                # Keep the introduction and an intact table example under separate citations.
                available = limit
                kinds = set()
                for row in rows:
                    kind = row.citations[0].table_no is not None
                    if kind in kinds and not (
                        self.section_context and year and not kind
                    ):
                        continue
                    snippet = self.option_excerpt(row, available)
                    if snippet:
                        snippets.append((label, snippet, row))
                        kinds.add(kind)
                        available -= len(snippet)
                continue
            for row in rows:
                body = preview(row)
                if len(body) > limit:
                    body = next(
                        (
                            l.strip()
                            for l in row.content.splitlines()
                            if l.strip()
                            and "://" not in l
                            and l.strip() in body
                            and len(l.strip()) <= limit
                        ),
                        "",
                    )
                if body:
                    snippets.append((label, body, row))
                    break
        if len({label for label, _, _ in snippets}) < 2:
            return False
        for label, body, row in snippets:
            self.cite(e, label, body, row)
        e.limits.append(
            "Multiple archived paths match this cycle. Confirm the edition before use. These excerpts do not verify current admissions."
            if year
            else "Several official archive paths match. Confirm the intended resource before use."
            if snippets[0][0].startswith("/")
            else "Several departments publish this resource. Choose the matching department. Archived excerpts do not verify current admission conditions."
        )
        self.audit.update(reason="department options", options=len(snippets))
        return True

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
            options = []
            selected = self.resolve_match(self.index, original, p, self.audit, options)
            if (
                self.resolve
                and options
                and self.may_list(p, options)
                and self.options(e, options, p.year)
            ):
                return []
            if selected:
                entry, specific = selected
                self.audit["specific"] = specific
                mark = perf_counter()
                rows = fetch(
                    self.knowledge.engine,
                    "archive_section",
                    lambda conn: self.read_section(conn, entry, specific),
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
                choose = self.select if self.resolve else highlights
                for body, row in choose(rows, original):
                    self.cite(e, "", body, row)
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


class Resolution(Locator):
    resolve = True


class ArchiveReview(Resolution):
    expanded = True
    read_section = staticmethod(verified_rows)


def navigation_alias(query):
    # Normalise only an explicit Roman Marathi request for a section within
    # a distinct named resource. Preserve the original safety-bearing text.
    marker = re.search(r"\badhik(?:ru|ri)t\s+page\s+kuthe\b", query, re.IGNORECASE)
    if marker:
        label = re.sub(
            r"\b(?:cha|chi|che)\s*$", "", query[: marker.start()], flags=re.IGNORECASE
        )
        parts = re.split(r"\s+in\s+", label, flags=re.IGNORECASE)
        if (
            len(parts) == 2
            and all(len(title_key(x).split()) >= 2 for x in parts)
            and title_key(parts[0]) != title_key(parts[1])
        ):
            return query + " (official page)"
    return query


class SectionReview(ArchiveReview):
    section_context = True

    def answer(self, query, *args, **kwargs):
        return super().answer(navigation_alias(query), *args, **kwargs)

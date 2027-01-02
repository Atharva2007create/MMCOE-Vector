"""Private navigation experiment. No benchmark labels or model requests."""

import re
from dataclasses import replace

from cited4 import Section, named, span
from context_nav import path_identity
from course_guide import COURSEBOOK, course_index
from locator import READ, fingerprint, safe_results, title_key
from navigator import released_preview, safe, supported
from reader import PROGRAMME, pointers
from scope4 import ROSTER
from sqlalchemy import text

# Rehydrate the actual second locator. Do not manufacture a citation by copying
# the direct version or by normalising arbitrary URLs.
SIBLINGS = text(
    READ.text.split("ORDER BY")[0]
    + """
 AND v.final_url=:destination AND c.id=ANY(:chunks)
 ORDER BY e.id LIMIT 65"""
)


def same_locator(direct, old):
    a, b = direct.citations[0], old.citations[0]
    fields = (
        "source",
        "title",
        "page",
        "section",
        "academic_year",
        "table_no",
        "row_no",
    )
    return bool(
        a.active
        and b.active
        and a.version != b.version
        and a.url != b.url
        and a.url == a.resolved_url == b.resolved_url
        and path_identity(b.url, a.url)
        and all(getattr(a, k) == getattr(b, k) for k in fields)
        and (direct.id, direct.verification, direct.content)
        == (old.id, old.verification, old.content)
    )


def identifies_programme(terms, text):
    # An acronym in a publication title can be spelled out on its cover.
    # Require all initials in order on adjacent words.
    words = [w for w in title_key(text).split() if w not in {"and", "of", "in"}]
    for term in terms:
        if not (4 <= len(term) <= 6):
            continue
        for i in range(len(words) - len(term) + 1):
            if "".join(w[0] for w in words[i : i + len(term)]) == term:
                return True
    return False


def table_preview(row, body, query):
    c = row.citations[0]
    # Some HTML tables are attached to the document with no section.
    # Identify the full requested title, not a token, before quoting a row.
    title = title_key(c.title)
    return bool(
        c.table_no is not None
        and not c.section
        and re.search(
            r"\b(?:organisation|organization|company|industry)\s*(?:name)?\s*:",
            body,
            re.IGNORECASE,
        )
        and (" " + title + " ") in (" " + title_key(query) + " ")
        and not re.search(
            r"\b(?:contact|name of student|student|candidate|applicant|employee|salary|email|mobile|staff|roll)\b",
            body,
            re.IGNORECASE,
        )
        and not ROSTER.search(body)
        and len(body) <= 300
        and span(row, body, query, contextual=True)
    )


def cover(row, query):
    """A requested publication's own title page, never instructions from inside it."""
    c = row.citations[0]
    if (
        c.page != 1
        or c.table_no is not None
        or c.section
        or not (
            COURSEBOOK.search(query)
            and COURSEBOOK.search(c.title)
            or re.search(r"\bbrochure\b", query, re.IGNORECASE)
            and re.search(r"\bbrochure\b", c.title, re.IGNORECASE)
        )
        or not safe(row.content, c.url)
    ):
        return ""
    # Require an actual programme/exam identifier, not just a matching year.
    terms = {
        w
        for w in title_key(c.title).split()
        if len(w) >= 3
        and w.isalpha()
        and w
        not in {
            "syllabus",
            "curriculum",
            "information",
            "brochure",
            "updated",
            "microsoft",
            "word",
            "for",
            "and",
            "the",
            "course",
            "admission",
            "graduate",
            "technical",
            "during",
            "structure",
            "docx",
            "pdf",
            "courses",
        }
    }
    head = []
    for line in row.content.splitlines():
        s = line.strip()
        if not s:
            continue
        if (
            len(s) > 120
            or len(" ".join(head + [s])) > 360
            or re.search(
                r"\(cid:|\[|@|:|[<>]|(?:^|\s)(?:Dr|Mr|Ms|Prof)\.", s, re.IGNORECASE
            )
        ):
            break
        head.append(s)
        text = " ".join(head)
        match = terms.intersection(
            title_key(text).split(), title_key(query).split()
        ) and (
            COURSEBOOK.search(text)
            or re.search(r"\bbrochure\b", text, re.IGNORECASE)
            or re.search(r"\b(?:engineering|technology)\b", s, re.IGNORECASE)
            and terms.intersection(title_key(s).split())
        )
        if match and supported(row, text) and span(row, text, query):
            return text
        if (
            COURSEBOOK.search(text)
            and re.fullmatch(r"(?:A\.?Y\.?\s+)?20\d\d[-–](?:20)?\d\d", s, re.IGNORECASE)
            and identifies_programme(terms.intersection(title_key(query).split()), text)
            and supported(row, text)
            and span(row, text, query)
        ):
            return text
    return ""


def index_line(row, body, query):
    c = row.citations[0]
    if c.table_no is not None and (m := PROGRAMME.fullmatch(row.content.strip())):
        # Treat the programme label as a locator only. No division, intake or
        # other cell is inferred from a fragment. Screen the full row as well.
        return (
            body == m["label"]
            and span(row, row.content.strip(), query)
            and safe(body, c.url)
        )
    return span(row, body, query)


class Grounded(Section):
    def orchestrate(self, *args, **kwargs):
        self._older = {}
        self._index_labels = set()
        try:
            return super().orchestrate(*args, **kwargs)
        finally:
            self._older.clear()
            self._index_labels.clear()

    def read_section(self, conn, entry, specific):
        rows = super().read_section(conn, entry, specific)
        dests = [a for a in self._aliases if a.canonical_version == entry.version]
        if not rows or len(dests) != 1:
            return rows
        dest = dests[0]
        ids = [
            r.id
            for r in rows
            if fingerprint(dest.version)
            in self.redirects.get((entry.version, r.id), ())
        ]
        if not ids:
            return rows
        archived = replace(entry, url=dest.original, version=dest.version)
        raw = (
            conn.execute(
                SIBLINGS,
                {
                    "version": archived.version,
                    "title": archived.title,
                    "url": archived.url,
                    "source": archived.source,
                    "status": archived.status,
                    "year": archived.academic_year,
                    "specific": False,
                    "heading": archived.section,
                    "destination": entry.url,
                    "chunks": ids,
                },
            )
            .mappings()
            .all()
        )
        if len(raw) <= 64:
            for other in safe_results(raw, archived):
                for r in rows:
                    if same_locator(r, other):
                        self._older[id(r)] = other
        return rows

    def select(self, rows, query):
        # Index entries are navigation targets. Only keep complete validated
        # lists selected by the existing navigator, not arbitrary document text.
        selected = list(super().select(rows, query))
        if self.audit.get("navigation_labels") or self.audit.get("course_references"):
            entries = pointers(rows, query) or course_index(rows, query)
            if entries and all(
                (s, r) in selected and index_line(r, s, query) for s, r in entries
            ):
                self._index_labels.update((id(r), s) for s, r in entries)
                yield from entries
                return
        if (
            selected
            and not self.audit.get("specific")
            and not self.audit.get("anchor")
            and not self.audit.get("confirmed_cycle")
            and not any(named(r, query) for _, r in selected)
        ):
            for r in rows:
                if id(r) in self.bindings and (s := cover(r, query)):
                    self._index_labels.add((id(r), s))
                    yield s, r
                    return
        yield from selected

    def cite(self, e, label, body, row):
        c = row.citations[0]
        bind = self.bindings.get(id(row))
        if not bind or not bind.supports(row, body):
            return
        before = len(e.blocks)
        table = bool(label) and table_preview(row, body, self.request)
        if table or (id(row), body) in self._index_labels:
            if not table and not index_line(row, body, self.request):
                return
            location = f"p. {c.page}" if c.page else label
            if c.table_no is not None:
                location += f", table {c.table_no}, row {c.row_no}"
            prefix = location if c.url in self._seen else f"{c.title} / {location}"
            e.add(
                "institutional", f"{prefix} — Official source excerpt: “{body}”", [row]
            )
            self._seen.add(c.url)
            self.audit.setdefault("spans", []).append(
                [
                    fingerprint(c.version),
                    fingerprint(row.id),
                    c.page,
                    c.table_no,
                    c.row_no,
                    fingerprint(body),
                ]
            )
        else:
            # Trim template markup at the boundary, never rewrite quoted text.
            trimmed = re.sub(r"^\s*\[wpseo_breadcrumb\]\s*", "", body)
            if trimmed and bind.supports(row, trimmed):
                body = trimmed
            super().cite(e, label, body, row)
        if len(e.blocks) == before:
            return
        old = self._older.get(id(row))
        if (
            old
            and same_locator(row, old)
            and supported(old, body)
            and safe(old.citations[0].title, old.citations[0].url)
        ):
            block = e.blocks.pop()
            e.add(
                "institutional",
                "Destination / archived redirect — " + block.text,
                [row, old],
            )
            if hasattr(self.knowledge, "items"):
                self.knowledge.items.append(old)
            self.audit.setdefault("paired_versions", []).append(
                [fingerprint(c.version), fingerprint(old.citations[0].version)]
            )
        # A short, explicitly requested department section can span two
        # chunks. Retain a complete continuation under its own evidence ID.
        follow = (
            self.additional.get(row.id) if label and named(row, self.request) else None
        )
        if not follow or ROSTER.search(c.title + " " + (c.section or "")):
            return
        link = self.bindings.get(id(follow))
        d = follow.citations[0]
        limit = min(360, self.option_limit - len(body))
        if (
            not link
            or limit < 48
            or (c.version, c.url, c.section, c.academic_year)
            != (d.version, d.url, d.section, d.academic_year)
            or not safe(follow.content, d.url)
        ):
            return
        s = released_preview(follow, limit)
        if (
            s
            and link.supports(follow, s)
            and title_key(s) not in title_key(body)
            and span(follow, s, self.request, contextual=True)
        ):
            self.additional.pop(row.id, None)
            self.additional.pop(follow.id, None)
            self.cite(e, label, s, follow)

"""Private edition-scoped semantic navigation. No evaluation labels or remote calls."""

import re
from threading import Lock
from urllib.parse import urlsplit

from app.knowledge.embeddings import MODEL_ID, LocalEncoder, vector_literal
from locator import (
    INJECTION,
    PRIVATE,
    READ,
    SectionReview,
    applicable,
    archive_choices,
    book,
    compact_preview,
    distinct_clauses,
    heading,
    official_url,
    restricted_passage,
    safe_results,
    title_key,
    tokens,
    verified_rows,
)
from sqlalchemy import text

_lock = Lock()
_encoder = None


def shared_encoder():
    global _encoder
    with _lock:
        if _encoder is None:
            _encoder = LocalEncoder(threads=1)
        return _encoder


def embed(query):
    encoder = shared_encoder()
    with _lock:
        return vector_literal(encoder.encode([query[:320]], "query")[0])


# Scope by edition and heading BEFORE ordering. Materialize the exact subset
# so approximate global nearest neighbours cannot hide a small edition.
SEMANTIC = text(
    "WITH edition AS MATERIALIZED ("
    + READ.text.split("ORDER BY")[0]
    + """
 LIMIT 513)
 SELECT edition.*,1-(b.embedding <=> CAST(:query AS vector)) AS similarity
 FROM edition JOIN kb_embedding b ON b.chunk_id=edition.id
 WHERE b.model_id=:model AND (SELECT count(*) FROM edition)<=512
 ORDER BY similarity DESC,edition.id LIMIT 12"""
)


def safe(text_value, url):
    return bool(text_value.strip()) and not (
        PRIVATE.search(text_value)
        or INJECTION.search(text_value)
        or restricted_passage(text_value, url)
        or "://" in text_value
    )


def excerpt_is_supported(snippet, body):
    # The renderer can mark an omitted span, never insert or reorder words.
    rest = " ".join(body.split())
    for part in snippet.split(" […] "):
        part = " ".join(part.split())
        if not part or part not in rest:
            return False
        rest = rest.partition(part)[2]
    return True


def edition_choices(options, year):
    established = archive_choices(options, year)
    if established or year or not 2 <= len(options) <= 4:
        return established
    # Multiple institutional navigation paths for an explicitly named
    # subsection. Do not choose a presumed canonical alias or combine years.
    if len({(book(e), heading(e), e.academic_year) for e, _ in options}) != 1:
        return []
    choices = {}
    for e, specific in options:
        path = urlsplit(e.url).path
        if (
            not specific
            or not heading(e)
            or heading(e) == book(e)
            or e.source != "MMCOE"
            or not official_url(e.url, e.source)
            or not re.fullmatch(r"/(?:[a-zA-Z0-9-]+/){1,4}", path)
            or path in choices
            or len(path) > 88
        ):
            return []
        choices[path] = (e, specific)
    return sorted(choices.items())


def source_label(row):
    c = row.citations[0]
    parts = [c.title]
    if c.section and title_key(c.section) != title_key(c.title):
        parts.append(c.section)
    return " / ".join(s for s in parts if s and len(s) <= 160 and safe(s, c.url))


def supported(row, body):
    c = row.citations[0]
    return bool(
        c.active
        and official_url(c.url, c.source)
        and (not c.resolved_url or official_url(c.resolved_url, c.source))
        and safe(body, c.url)
        and excerpt_is_supported(body, row.content)
        and (not PRIVATE.search(row.content) or body == c.section)
    )


class Navigator(SectionReview):
    choices = staticmethod(edition_choices)

    def orchestrate(self, e, p, intents, query, *, plan=None):
        self.request = e.original_query or query
        self.parameters = p
        self.extra = []
        return super().orchestrate(e, p, intents, query, plan=plan)

    def read_section(self, conn, entry, specific):
        base = verified_rows(conn, entry, specific)
        # Do not search behind a privacy refusal or merge multiple editions.
        if not base or len(base) < 5 or self.audit.get("reason") == "ambiguous":
            return base
        if applicable(entry, self.parameters, self.request):
            return []
        rows = (
            conn.execute(
                SEMANTIC,
                {
                    "version": entry.version,
                    "title": entry.title,
                    "url": entry.url,
                    "source": entry.source,
                    "status": entry.status,
                    "year": entry.academic_year,
                    "specific": specific,
                    "heading": entry.section,
                    "model": MODEL_ID,
                    "query": embed(self.request),
                },
            )
            .mappings()
            .all()
        )
        scores = {r["id"]: r["similarity"] for r in rows}
        candidates = safe_results(rows, entry)
        terms = tokens(self.request)
        for r in candidates:
            c = r.citations[0]
            if (not c.resolved_url or official_url(c.resolved_url, c.source)) and safe(
                r.content, c.url
            ):
                coverage = len(terms & tokens(r.content)) / max(1, len(terms))
                self.extra.append((scores[r.id] + 0.12 * coverage, r))
        self.extra.sort(key=lambda pair: (-pair[0], pair[1].id))
        self.audit["semantic_candidates"] = len(self.extra)
        return base

    def select(self, rows, query):
        chosen = list(distinct_clauses(rows, query))
        yield from chosen
        available = 2100 - sum(len(s) for s, _ in chosen)
        existing = {r.id for _, r in chosen}
        used = [tokens(s) for s, _ in chosen]
        terms = tokens(query)
        if available < 70:
            return
        for score, r in self.extra:
            if r.id in existing or score < 0.80:
                continue
            if hasattr(self.knowledge, "items"):
                self.knowledge.items.append(r)
            c = r.citations[0]
            if c.table_no is not None:
                options = [r.content.strip()]
            else:
                options = [line.strip() for line in r.content.splitlines()]
            options.sort(key=lambda line: -len(terms & tokens(line)))
            for snippet in options:
                words = tokens(snippet)
                if (
                    len(snippet) > min(available, 420)
                    or len(words) < 4
                    or not terms & words
                    or any(len(w & words) >= 0.8 * len(words) for w in used)
                    or not supported(r, snippet)
                ):
                    continue
                self.audit["semantic_excerpt"] = True
                yield snippet, r
                return

    def cite(self, e, label, body, row):
        if not supported(row, body):
            self.audit["blocked"] = self.audit.get("blocked", 0) + 1
            return
        title = source_label(row)
        prefix = " — ".join(x for x in [label, title] if x)
        e.add("institutional", f"{prefix} — Official source excerpt: “{body}”", [row])


def released_preview(row, limit):
    sn = compact_preview(row, limit)
    if sn and supported(row, sn):
        return sn
    if row.citations[0].table_no is not None or PRIVATE.search(row.content):
        return ""
    # Joined lines may look like identifiers even when the opening line is safe.
    # Use only complete lines in the screened preview, never a redacted substring.
    for line in row.content.splitlines():
        line = line.strip()
        if 0 < len(line) <= limit and line in sn and supported(row, line):
            return line
    return ""


class ScopedNavigator(Navigator):
    option_excerpt = staticmethod(released_preview)

    def may_list(self, p, options):
        if super().may_list(p, options):
            return True
        # Only list distinct paths for a single already resolved department
        # with the exact same named section. Never infer UG versus PG.
        return bool(
            len(p.branches) == 1
            and not (p.year or p.route or p.programme)
            and all(
                s
                and heading(e) == title_key(p.branches[0])
                and not applicable(e, p, self.request)
                for e, s in options
            )
            and edition_choices(options, None)
        )

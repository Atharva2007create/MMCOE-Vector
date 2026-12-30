"""Bounded navigation by the document's own course index, private only."""

import re
from collections import defaultdict

from edition import cycles
from navigator import safe, supported
from precise import requested_terms
from public_index import IndexNavigator

COURSEBOOK = re.compile(
    r"\b(?:syllabus|curriculum|course structure|course outline)\b", re.IGNORECASE
)
ITEM = re.compile(
    r"(?:Sr\.?\s*No\.?|Course Code|Code):\s*([A-Z0-9-]{2,25})\s*;\s*(?:Description|Course Title|Subject|Course Name):\s*([^;\n]{3,105});\s*Page(?: No\.?)?:\s*([1-9]\d{0,3})",
    re.IGNORECASE,
)


def course_index(rows, query):
    if not rows:
        return []
    ref = rows[0].citations[0]
    if not (
        COURSEBOOK.search(ref.title) and COURSEBOOK.search(query)
    ) or requested_terms(query, ref):
        return []
    if cycles(query) and cycles(query) != {ref.academic_year}:
        return []
    groups = defaultdict(list)
    for row in rows:
        c = row.citations[0]
        if (
            c.page is None
            or c.table_no is None
            or c.row_no is None
            or (c.version, c.url, c.title, c.academic_year, c.section)
            != (ref.version, ref.url, ref.title, ref.academic_year, ref.section)
        ):
            continue
        body = row.content.strip()
        m = ITEM.fullmatch(body)
        if not m or not safe(body, c.url) or not supported(row, body):
            continue
        groups[c.page, c.table_no].append((c.row_no, m[1].lower(), body, row))
    if len(groups) != 1:
        return []
    matches = next(iter(groups.values()))
    if (
        not 2 <= len(matches) <= 10
        or len({x[1] for x in matches}) != len(matches)
        or len({x[0] for x in matches}) != len(matches)
    ):
        return []
    if sum(len(x[2]) for x in matches) > 1050:
        return []
    return [(s, r) for _, _, s, r in sorted(matches, key=lambda x: x[0])]


class GuideNavigator(IndexNavigator):
    def select(self, rows, query):
        if self.audit.get("confirmed_cycle"):
            yield from super().select(rows, query)
            return
        entries = course_index(rows, query)
        if not entries:
            yield from super().select(rows, query)
            return
        # Keep the opening context and actual page references. Do not append
        # guessed page numbers, unrelated paragraphs or placeholders.
        first = next(
            (
                (s, r)
                for s, r in super().select(rows, query)
                if r.citations[0].table_no is None and len(s) <= 680
            ),
            None,
        )
        if first:
            yield first
        self.audit["course_references"] = len(entries)
        yield from entries

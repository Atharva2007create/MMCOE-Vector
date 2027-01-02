"""Private navigation by public programme labels, course titles and FAQ headings.

The index is a set of pointers, never a statement about eligibility or intake.
"""

import re

from course_guide import GuideNavigator
from edition import cycles
from navigator import safe, supported
from precise import requested_terms

PROGRAMME = re.compile(
    r"(?P<label>Sr\.?\s*No\.?:\s*(?P<number>[1-9]\d?);\s*(?:Programme/Course Name|Programme Name|Course Name):\s*(?P<name>[^;:]{3,110}));\s*Faculty Name:\s*[^;]+;.+",
    re.IGNORECASE | re.DOTALL,
)
COURSE = re.compile(
    r"(?P<code>[A-Z]{2,4}\d{2}[A-Z]{2,5}\d{3})\s+[A-Za-z][\w .,&()/-]{3,88}\s+[A-Z]{2,6}"
)
QUESTION = re.compile(r"Q\.?\s*[^?]{6,118}\?")


def pointers(rows, query):
    if not rows:
        return []
    ref = rows[0].citations[0]
    if (
        requested_terms(query, ref)
        or (cycles(query) and cycles(query) != {ref.academic_year})
        or re.search(
            r"\b(?:feedback|form|roster|staff|member|student)\b",
            ref.title,
            re.IGNORECASE,
        )
    ):
        return []
    faq = re.search(r"\bFAQs?\b", ref.title, re.IGNORECASE)
    curriculum = re.search(r"\bcurriculum\b", ref.title, re.IGNORECASE)
    entries = []
    seen = set()
    table = None
    for row in rows:
        c = row.citations[0]
        if (
            c.source,
            c.version,
            c.url,
            c.title,
            c.section,
            c.academic_year,
            row.verification,
        ) != (
            ref.source,
            ref.version,
            ref.url,
            ref.title,
            ref.section,
            ref.academic_year,
            rows[0].verification,
        ):
            return []
        if not c.page or not safe(row.content, c.url):
            continue
        if faq or curriculum:
            if c.table_no is not None:
                continue
            for line in row.content.splitlines():
                line = line.strip()
                match = (QUESTION if faq else COURSE).fullmatch(line)
                if (
                    not match
                    or "://" in line
                    or "(cid:" in line
                    or not supported(row, line)
                ):
                    continue
                tag = line.casefold() if faq else match["code"]
                if tag not in seen:
                    entries.append((line, row))
                    seen.add(tag)
                if len(entries) == 8:
                    break
            if len(entries) == 8:
                break
        elif c.table_no is not None:
            m = PROGRAMME.fullmatch(row.content.strip())
            if not m or not c.row_no or not supported(row, m["label"]):
                return []
            here = (c.page, c.table_no)
            name = " ".join(m["name"].casefold().split())
            if (
                (table and table != here)
                or name in seen
                or int(m["number"]) != len(entries) + 1
            ):
                return []
            if entries and c.row_no != entries[-1][1].citations[0].row_no + 1:
                return []
            table = here
            seen.add(name)
            entries.append((m["label"], row))
    if not 3 <= len(entries) <= 14 or sum(len(s) for s, _ in entries) > 1200:
        return []
    return entries


class Reader(GuideNavigator):
    def select(self, rows, query):
        if self.audit.get("confirmed_cycle") or self.audit.get("specific"):
            yield from super().select(rows, query)
            return
        entries = pointers(rows, query)
        if not entries or not all(id(r) in self.bindings for _, r in entries):
            yield from super().select(rows, query)
            return
        self.audit["navigation_labels"] = len(entries)
        yield from entries

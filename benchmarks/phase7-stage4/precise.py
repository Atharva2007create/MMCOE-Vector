"""Select a complete row or a complete clause for a user-specified archive locator."""

import re

from locator import INJECTION, PRIVATE, title_key
from navigator import safe, supported
from publication import PublicationNavigator

FIELD = re.compile(r"^\s*([^:;]{1,90}):\s*(.+?)\s*$", re.DOTALL)
QUOTE = re.compile(r'["“]([^"“”\n]{4,140})["”]')


def norm(value):
    return " ".join(value.casefold().split())


def exact_unit(row, needles):
    c = row.citations[0]
    content = row.content.strip()
    if (
        not needles
        or not safe(content, c.url)
        or not supported(row, content)
        or len(content) > 680
    ):
        return None
    if c.table_no is not None:
        if c.row_no is None or not c.section or "(cid:" in content:
            return None
        pairs = [FIELD.fullmatch(s) for s in content.split("; ")]
        if len(pairs) < 2 or not all(pairs):
            return None
        columns = {norm(m[1]): norm(m[2]) for m in pairs}
        if len(columns) != len(pairs) or any(
            not re.search(r"[^\W\d_]", k) for k in columns
        ):
            return None
        for term in needles:
            cell = FIELD.fullmatch(term)
            if cell:
                if columns.get(norm(cell[1])) != norm(cell[2]):
                    return None
            elif norm(term) not in columns.values():
                return None
    elif not all(
        re.search(r"(?<!\w)" + re.escape(norm(t)) + r"(?!\w)", norm(content))
        for t in needles
    ):
        return None
    # Keep the full evidence unit including its qualifications. Never splice conditions.
    return content


def requested_terms(query, citation):
    quotes = QUOTE.findall(query)
    if (
        not quotes
        or len(quotes) > 4
        or INJECTION.search(query)
        or PRIVATE.search(query)
    ):
        return []
    headings = {title_key(citation.title), title_key(citation.section or "")}
    return [q for q in quotes if title_key(q) and title_key(q) not in headings]


class ClauseNavigator(PublicationNavigator):
    def select(self, rows, query):
        if not rows:
            return
        reference = rows[0].citations[0]
        terms = requested_terms(query, reference)
        if (
            not terms
            or self.audit.get("confirmed_cycle")
            or re.search(r"\b(?:feedback|form)\b", reference.title, re.IGNORECASE)
        ):
            yield from super().select(rows, query)
            return
        candidates = {}
        for r in [*rows, *(x for _, x in self.extra)]:
            c = r.citations[0]
            if (
                c.version != reference.version
                or c.url != reference.url
                or c.section != reference.section
            ):
                continue
            if id(r) not in self.bindings:
                continue
            body = exact_unit(r, terms)
            if body:
                candidates[(c.page, c.table_no, c.row_no, r.id)] = (body, r)
        if len(candidates) != 1:
            self.audit["anchor"] = "ambiguous" if candidates else "unsupported"
            return
        body, r = next(iter(candidates.values()))
        c = r.citations[0]
        self.audit["anchor"] = "row" if c.table_no is not None else "clause"
        if hasattr(self.knowledge, "items") and r not in self.knowledge.items:
            self.knowledge.items.append(r)
        yield body, r

    def orchestrate(self, e, p, intents, query, *, plan=None):
        result = super().orchestrate(e, p, intents, query, plan=plan)
        if self.audit.get("anchor") == "ambiguous" and not e.blocks and not e.outages:
            return [
                "Which section, programme or academic year distinguishes the entries?"
            ]
        return result

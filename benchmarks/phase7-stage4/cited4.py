"""Conservative private locator. Keep named section evidence separate from file pointers."""

import re

from edition import cycles
from locator import fingerprint, title_key
from navigator import safe
from precise import requested_terms
from scope4 import ROSTER, Scope


def named(row, query):
    c = row.citations[0]
    term = title_key(c.section or "")
    return bool(term and (" " + term + " ") in (" " + title_key(query) + " "))


def span(row, body, query, *, contextual=False):
    c = row.citations[0]
    if (
        not safe(c.title, c.url)
        or not safe(body, c.url)
        or c.section
        and not safe(c.section, c.url)
        or ROSTER.search(c.title + " " + (c.section or ""))
        or (not contextual and ROSTER.search(body))
        or (
            contextual
            and re.search(
                r"(?i)\b(?:students? (?:list|name|id)|list of students|roll (?:number|no)|internship (?:roster|list)|placed students|prn|registration no)\b",
                body,
            )
        )
        or re.search(
            r"\[(?:vc_|et_)|\(cid:|\b(?:student name|roll no|enrollment no)\b",
            body,
            re.IGNORECASE,
        )
    ):
        return False
    if cycles(query) and cycles(body) and not cycles(query) & cycles(body):
        return False
    if c.table_no is not None:
        # Partial table cells can silently omit a condition.
        if not c.row_no or body.strip() != row.content.strip():
            return False
        cells = body.split("; ")
        if len(cells) < 2 or not all(
            ":" in x and all(t.strip() for t in x.split(":", 1)) for x in cells
        ):
            return False
    return True


class Cited(Scope):
    contextual = False

    def cite(self, e, label, body, row):
        c = row.citations[0]
        binding = self.bindings.get(id(row))
        if not binding or not binding.supports(row, body):
            return
        anchor = self.audit.get("anchor") in {"clause", "row"} and requested_terms(
            self.request, c
        )
        if not (named(row, self.request) or anchor) or not span(
            row, body, self.request, contextual=self.contextual
        ):
            self.pointer(e, label, row)
            return
        parts = [label, c.title, c.section]
        if c.table_no is not None:
            parts.append(f"Table {c.table_no}, row {c.row_no}")
        elif c.page:
            parts.append(f"p. {c.page}")
        prefix = " / ".join(dict.fromkeys(s for s in parts if s and safe(s, c.url)))
        e.add("institutional", f"{prefix} — Official source excerpt: “{body}”", [row])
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
        if alias := self.redirects.get((c.version, row.id)):
            self.audit.setdefault("locations", []).append(
                [fingerprint(c.version), fingerprint(row.id), sorted(alias)]
            )

    def orchestrate(self, e, p, intents, query, *, plan=None):
        prior = super().orchestrate(e, p, intents, query, plan=plan)
        a = self.audit
        if a.get("spans"):
            a["hint"] = (
                "paths" if len({c.url for c in e.citations.values()}) > 1 else "path"
            )
        if (
            not e.blocks
            and a.get("reason") == "scope"
            and "course" in a["matches"].values()
        ):
            a["hint"] = "course"
        if (
            not e.blocks
            and a.get("hint") == "edition"
            and re.search(r"\b20\d{2}\b", e.original_query or query)
        ):
            return []
        return prior


class Section(Cited):
    """Keep protected headers blocked. A prose mention alone does not identify a roster."""

    contextual = True

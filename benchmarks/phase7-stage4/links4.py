"""Private link-first rendering. Resolve actual archive pointers, not arbitrary lines."""

import re

from edition import cycles
from locator import fingerprint, title_key
from navigator import safe
from precise import requested_terms
from scope4 import ROSTER, Scope


def section_span(row, body, query):
    c = row.citations[0]
    name = title_key(c.section or "")
    if not name or " " + name + " " not in " " + title_key(query) + " ":
        return None
    if ROSTER.search(c.title + " " + name) or re.search(
        r"\[(?:vc_|et_)|\(cid:|(?:\b\d+\b\s+){4}|https?://", body, re.IGNORECASE
    ):
        return None
    if c.table_no is not None:
        if (
            c.row_no is None
            or body.strip() != row.content.strip()
            or len(body) > 280
            or not all(":" in x for x in body.split("; "))
        ):
            return None
        return body
    # One coherent, independently screened heading or first sentence.
    for line in row.content.splitlines():
        text = line.strip()
        if not text or text not in body:
            continue
        if title_key(text) == name:
            return text
        sentence = re.split(r"(?<=[.!?।])\s+", text, 1)[0]
        if (
            24 <= len(sentence) <= 240
            and sentence[-1] in ".!?।"
            and safe(sentence, c.url)
            and not re.search(r"\b(?:mr|ms|dr|prof)\.", sentence, re.IGNORECASE)
        ):
            return sentence
    return None


class Links(Scope):
    def cite(self, e, label, body, row):
        c = row.citations[0]
        bind = self.bindings.get(id(row))
        if not bind or not bind.supports(row, body) or c.url in self._seen:
            return
        anchors = requested_terms(self.request, c)
        snippet = (
            body
            if anchors and self.audit.get("anchor") in ("row", "clause")
            else section_span(row, body, self.request)
        )
        if (
            not snippet
            or ROSTER.search(c.title + " " + (c.section or "") + " " + snippet)
            or not bind.supports(row, snippet)
            or not safe(c.title, c.url)
            or (c.section and not safe(c.section, c.url))
        ):
            self.pointer(e, label, row)
            return
        if (
            cycles(self.request)
            and cycles(snippet)
            and not cycles(self.request) & cycles(snippet)
        ):
            self.pointer(e, label, row)
            return
        parts = [label, c.title, c.section]
        if c.table_no is not None:
            parts.append(f"Table {c.table_no}, row {c.row_no}")
        prefix = " / ".join(dict.fromkeys(s for s in parts if s and safe(s, c.url)))
        e.add(
            "institutional", f"{prefix} — Official source excerpt: “{snippet}”", [row]
        )
        self._seen.add(c.url)
        self.audit.setdefault("spans", []).append(
            [
                fingerprint(c.version),
                fingerprint(row.id),
                c.page,
                c.table_no,
                c.row_no,
                fingerprint(snippet),
            ]
        )
        if alias := self.redirects.get((c.version, row.id)):
            self.audit.setdefault("locations", []).append(
                [fingerprint(c.version), fingerprint(row.id), sorted(alias)]
            )

    def orchestrate(self, e, p, intents, query, *, plan=None):
        prior = super().orchestrate(e, p, intents, query, plan=plan)
        if self.audit.get("spans"):
            self.audit["hint"] = "paths" if len(e.citations) > 1 else "path"
        if (
            not e.blocks
            and self.audit.get("reason") == "scope"
            and "course" in self.audit["matches"].values()
        ):
            self.audit["hint"] = "course"
        return prior

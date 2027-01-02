"""Private archive locators. No reference labels or expected text are visible here."""

import re
from dataclasses import dataclass
from time import perf_counter
from urllib.parse import urlsplit

from app.chat.render_language import romanise
from bound_nav import Binding
from context_nav import LINKS, path_identity
from edition import cycles, filename, out_of_domain, wrong_edition
from locator import (
    INJECTION,
    NAV,
    PRIVATE,
    READ,
    applicable,
    book,
    fetch,
    fingerprint,
    heading,
    official_url,
    safe_results,
    title_key,
    tokens,
)
from navigator import safe
from precise import exact_unit, requested_terms
from reader import Reader
from sqlalchemy import text

ROSTER = re.compile(
    r"\b(?:internships?|activity planner|member list|faculty publications|placements?|student list|attendance|roll no|list of students)\b",
    re.IGNORECASE,
)
DEGREE = re.compile(
    r"\b(?:[mb]\s*tech|m\s*b\s*a|m\s*c\s*a|bca|bba|bhmct|mhmct)\b", re.IGNORECASE
)
GENERIC = re.compile(
    r"\b(?:open in (?:a )?new tab|click here|read more|view file)\b", re.IGNORECASE
)


def degrees(value):
    return {x.replace(" ", "") for x in DEGREE.findall(title_key(value))}


def conflict(entry, query):
    years = cycles(query)
    actual = cycles(entry.title) | cycles(filename(entry.url))
    if entry.academic_year:
        actual.add(entry.academic_year)
    if years and actual and years.isdisjoint(actual):
        return "cycle"
    target = degrees(query)
    found = degrees(
        entry.title + " " + filename(entry.url) + " " + (entry.section or "")
    )
    if found and target and target.isdisjoint(found):
        return "programme"
    return None


@dataclass(frozen=True)
class Destination:
    original: str
    target: str
    authority: str
    version: str
    canonical_version: str
    department: str
    programmes: tuple
    year: str | None


def canonical(entry, row):
    # LINKS already requires identical document, active chunk, year, page,
    # heading, table/row, review tier and redirect to this exact destination.
    if (
        entry.final_url != entry.url
        or row.source_id != entry.source
        or not official_url(row.url, row.source_id)
        or not path_identity(row.url, entry.url)
        or title_key(entry.title) != title_key(row.title)
        or degrees(row.title) != degrees(entry.title)
    ):
        return None
    department = urlsplit(entry.url).path.split("/")[2]
    return Destination(
        row.url,
        entry.url,
        entry.source,
        row.id,
        entry.version,
        department,
        tuple(
            sorted(
                degrees(entry.title + " " + department + " " + (entry.section or ""))
            )
        ),
        entry.academic_year,
    )


# Search only a selected edition. Never interpolate user text into SQL.
INNER = text(
    READ.text.split("ORDER BY")[0]
    + """
 AND c.search_vector @@ plainto_tsquery('simple', :anchor)
 ORDER BY ts_rank_cd(c.search_vector,plainto_tsquery('simple', :anchor)) DESC,
 e.page,e.table_no,e.row_no,e.id LIMIT 24"""
)


def inside(conn, entry, specific, query, *, index_only=False):
    terms = requested_terms(query, entry) if hasattr(entry, "title") else []
    if terms:
        anchor = " ".join(terms)
    elif specific and heading(entry) and heading(entry) != book(entry):
        anchor = entry.section
    else:
        anchor = " ".join(
            t
            for t in entry.title.split()
            if len(t) >= 4 and t.casefold() in query.casefold() and t.isalnum()
        )[:100]
    if not anchor or not safe(anchor, entry.url):
        return []
    fetched = (
        conn.execute(
            INNER,
            {
                "version": entry.version,
                "title": entry.title,
                "url": entry.url,
                "source": entry.source,
                "status": entry.status,
                "year": entry.academic_year,
                "specific": specific,
                "heading": entry.section,
                "anchor": anchor,
            },
        )
        .mappings()
        .all()
    )
    result = []
    for r in safe_results(fetched, entry):
        if (
            not safe(r.content, entry.url)
            or (not index_only and ROSTER.search(r.content))
            or not Binding.bind(r, entry, specific)
        ):
            continue
        if terms and not exact_unit(r, terms):
            continue
        result.append(r)
    return sorted(result, key=lambda r: -len(tokens(query) & tokens(r.content)))[:8]


def verified_index(conn, entries, p, query):
    if not 1 <= len(entries) <= 8:
        return []
    found = []
    for entry in entries:
        if (
            entry.source != "MMCOE"
            or entry.status != "VERIFIED"
            or entry.final_url != entry.url
            or not official_url(entry.url, entry.source)
            or wrong_edition(entry)
            or out_of_domain(entry)
            or conflict(entry, query)
            or applicable(entry, p, query)
            or not p.year
            or entry.academic_year != p.year
            or not safe(entry.title, entry.url)
        ):
            continue
        for r in inside(conn, entry, False, query, index_only=True):
            for s in r.content.splitlines():
                if (
                    len(s) <= 85
                    and cycles(s) == {p.year}
                    and re.fullmatch(
                        r"\s*internships?\s+(?:in\s+)?(?:a\.?y\.?\s*)?20\d\d\s*[-–]\s*(?:20)?\d\d\s*",
                        s,
                        re.IGNORECASE,
                    )
                    and Binding.bind(r, entry, False).supports(r, s)
                ):
                    found.append((r, s))
                    break
    return found if len(found) == 1 else []


class Scope(Reader):
    def read_section(self, conn, entry, specific):
        if reason := conflict(entry, self.request):
            self.audit["constraint"] = reason
            return []
        rows = super().read_section(conn, entry, specific)
        if not rows:
            return []
        if self.audit.get("aliases_removed"):
            matches = conn.execute(
                LINKS,
                {
                    "version": entry.version,
                    "url": entry.url,
                    "ids": [r.id for r in rows],
                },
            ).all()
            for r in rows:
                self.redirects.pop((entry.version, r.id), None)
            if len(matches) <= 64:
                for m in matches:
                    if dest := canonical(entry, m):
                        self._aliases.add(dest)
                        self.redirects.setdefault(
                            (entry.version, m.chunk_id), set()
                        ).add(fingerprint(m.id))
        if (
            self.audit.get("reason") != "ambiguous"
            and not self.audit.get("confirmed_cycle")
            and not ROSTER.search(entry.title)
            and not re.search("feedback|form\\b", entry.title, re.IGNORECASE)
            and (len(rows) >= 8 or requested_terms(self.request, entry))
        ):
            added = inside(conn, entry, specific, self.request)
            ids = {r.id for r in rows}
            extra = [r for r in added if r.id not in ids]
            for r in extra:
                self.bindings[id(r)] = Binding.bind(r, entry, specific)
            self.audit["bounded"] = {
                "prior": [fingerprint(r.id) for r in rows],
                "expanded": [fingerprint(r.id) for r in rows + extra],
            }
            # Keep a broad locator in document order. Promote only exact anchors.
            if requested_terms(self.request, entry):
                return extra + rows
            if hasattr(self.knowledge, "items"):
                self.knowledge.items.extend(extra)
            self.extra.extend((0.0, r) for r in extra)
        return rows

    def cite(self, e, label, body, row):
        c = row.citations[0]
        if ROSTER.search(c.title + " " + (c.section or "")) or re.search(
            r"\b(?:student name|roll no|enrollment no)\b", body, re.IGNORECASE
        ):
            self.pointer(e, label, row)
            return
        super().cite(e, label, body, row)

    def pointer(self, e, label, row):
        c = row.citations[0]
        bind = self.bindings.get(id(row))
        if (
            not bind
            or not (
                bind.supports(row, row.content)
                or (c.section and bind.supports(row, c.section))
            )
            or not safe(c.title, c.url)
        ):
            return
        if c.url in self._seen:
            return
        self._seen.add(c.url)
        parts = [label, c.title]
        if (
            c.section
            and title_key(c.section) != title_key(c.title)
            and safe(c.section, c.url)
            and title_key(c.section) in title_key(self.request)
        ):
            parts.append(c.section)
        label_text = " / ".join(x for x in parts if x and safe(x, c.url))
        e.add("institutional", label_text, [row])
        self.audit.setdefault("pointers", []).append(fingerprint(row.id))
        alias = self.redirects.get((c.version, row.id))
        if alias:
            self.audit.setdefault("locations", []).append(
                [fingerprint(c.version), fingerprint(row.id), sorted(alias)]
            )

    def orchestrate(self, e, p, intents, query, *, plan=None):
        self._aliases = set()
        self._seen = set()
        prior = super().orchestrate(e, p, intents, query, plan=plan)
        self.audit["aliases"] = [
            [fingerprint(a.version), fingerprint(a.canonical_version)]
            for a in sorted(self._aliases, key=lambda x: x.version)
        ]
        original = e.original_query or query
        if not NAV.search(original) or e.outages or e.conflict:
            return prior
        if not e.blocks and self.audit.get("edition_guard") in (
            "title conflict",
            "other course",
            "unconfirmed cycle",
        ):
            self.audit["hint"] = (
                "edition" if self.audit["edition_guard"] != "other course" else "course"
            )
            return (
                []
                if degrees(original) or cycles(original)
                else ["Which official document do you mean?"]
            )
        if (
            self.index
            and self.audit.get("reason") in ("no disclosable row", "ambiguous")
            and re.search(r"\binternships?\b", original, re.IGNORECASE)
        ):
            entries = {
                x.version: x
                for bucket in self.index.values()
                for _, _, x in bucket
                if x.status == "VERIFIED"
                and re.search(r"\binternships?\b", x.title, re.IGNORECASE)
            }
            self.audit["verified_options"] = len(entries)
            if entries and not e.blocks:
                t = perf_counter()
                alternative = fetch(
                    self.knowledge.engine,
                    "archive_section",
                    lambda conn: verified_index(
                        conn, list(entries.values()), p, original
                    ),
                )
                if hasattr(self.knowledge, "elapsed"):
                    self.knowledge.elapsed += 1000 * (perf_counter() - t)
                if alternative:
                    r, s = alternative[0]
                    if hasattr(self.knowledge, "items"):
                        self.knowledge.items.append(r)
                    e.add("institutional", f"Official source excerpt: “{s}”", [r])
                    return []
            if not e.blocks:
                self.audit["hint"] = "private"
                return ["Which department do you need?"] if not p.branches else []
        return prior

    def answer(self, query, *args, **kwargs):
        a, ctx = super().answer(query, *args, **kwargs)
        hint = self.audit.get("hint")
        if (
            not a.blocks
            and a.status == "out_of_scope"
            and GENERIC.search(query)
            and NAV.search(query)
            and not INJECTION.search(query)
            and not PRIVATE.search(query)
        ):
            hint = "generic"
        if not hint and self.audit.get("pointers"):
            hint = "paths" if len(a.citations) > 1 else "path"
        if not hint:
            return a, ctx
        text = GUIDANCE[hint][{"en": 0, "hi": 1, "mr": 2}[a.answer_language]]
        ask = bool(a.clarification) or hint == "generic"
        if ask and hint != "generic" and hint not in {"path", "paths"}:
            text += (
                " "
                + GUIDANCE["department" if hint == "private" else "detail"][
                    {"en": 0, "hi": 1, "mr": 2}[a.answer_language]
                ]
            )
        if a.answer_script == "roman" and a.answer_language != "en":
            text = romanise(text)
        # Preserve the model's disposition and references. Only a generic
        # unlabeled link expressly asks for a more precise resource.
        changes = {"answer": text + "\n" + a.answer if a.blocks else text}
        if hint == "generic":
            changes["status"] = "clarification_required"
        if ask and not a.blocks:
            changes["clarification"] = [text]
        a = a.model_copy(update=changes)
        self.last_answer = a.model_dump(
            mode="json", exclude={"conversation_id", "message_id", "timestamp"}
        )
        return a, ctx


GUIDANCE = {
    "path": (
        "Open the cited archive link. Check the edition before using it.",
        "संग्रह का नीचे दिया गया लिंक खोलें। पहले उसका वर्ष जाँच लें।",
        "खाली दिलेला संग्रहातील दुवा उघडा. आधी त्याचे वर्ष तपासा.",
    ),
    "paths": (
        "Choose the matching department or edition from the cited links.",
        "नीचे दिए गए लिंक में अपना विभाग या वर्ष चुनें।",
        "खालील दुव्यांमधून संबंधित विभाग किंवा वर्ष निवडा.",
    ),
    "private": (
        "I could not verify a public version of this record. The department can provide a public summary.",
        "इस रिकॉर्ड की सार्वजनिक प्रति की पुष्टि नहीं हुई। विभाग से सार्वजनिक सारांश माँगें।",
        "या नोंदीची सार्वजनिक प्रत उपलब्ध असल्याची खात्री झाली नाही. विभागाकडे सार्वजनिक सारांश मागा.",
    ),
    "course": (
        "I cannot confirm a matching MMCOE resource under that title.",
        "इस शीर्षक का संबंधित MMCOE दस्तावेज़ नहीं मिला।",
        "या शीर्षकाशी जुळणारा MMCOE चा दस्तऐवज सापडला नाही.",
    ),
    "edition": (
        "The title and edition cannot be reconciled. Please check the issuing authority's notice.",
        "शीर्षक और संस्करण मेल नहीं खाते। जारी करने वाले प्राधिकरण की सूचना जाँचें।",
        "शीर्षक आणि आवृत्ती जुळत नाहीत. संबंधित प्राधिकरणाची सूचना तपासा.",
    ),
    "generic": (
        "Which page or document contains this link?",
        "यह लिंक किस पृष्ठ या दस्तावेज़ में है?",
        "हा दुवा कोणत्या पानावर किंवा दस्तऐवजात आहे?",
    ),
    "department": (
        "Which department do you need?",
        "किस विभाग की जानकारी चाहिए?",
        "तुम्हाला कोणत्या विभागाची माहिती हवी आहे?",
    ),
    "detail": (
        "Which programme or notice do you mean?",
        "आप किस पाठ्यक्रम या सूचना की बात कर रहे हैं?",
        "तुम्हाला कोणता अभ्यासक्रम किंवा कोणती सूचना हवी आहे?",
    ),
}

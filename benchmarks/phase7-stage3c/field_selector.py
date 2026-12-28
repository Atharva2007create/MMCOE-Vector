"""Bounded, private reranking of already screened Transfer windows."""

import re

from app.knowledge.document_evidence import EvidencePackage
from bounded_selection import blocked
from clause_selection import SCHEME_SECTIONS
from focus_selector import _ACTIVE, view
from passage_choice import allowed
from selection import select_passages
from transfer_selector import Transfer

# Fields with recognisable answer formats. Never extract facts or override filters.
PATTERNS = {
    "location": (
        r"\broom\b|कमरा|कक्ष क्रमांक|खोली",
        r"\b(?:lab|room|hall|block)\s*(?:no\.?|number|#)\s*[:.-]?\s*[a-z]{0,3}[- ]?\d",
    ),
    "device": (
        r"\bdevices?\b|उपकरण",
        r"\b(?:computer|smartphone|desktop|laptop|mobile|tablet|phone)s?\b(?!\s*(?:no\b|number|contact|otp))",
    ),
    "income": (
        r"\bincome\s+(?:limit|ceiling)|उत्पन्न मर्यादा|आय सीमा",
        r"\bincome\b.{0,50}(?:limit|less|lakh|exceed|rs\.?|[<>])",
    ),
    "percentage": (r"percent|प्रतिशत|टक्क|takke", r"\d(?:\.\d+)?\s*(?:%|percent)"),
    "category": (
        r"\b(?:group|category|class)\s*[-:]?\s*\d+",
        r"\b(?:group|category|class)\s*[-:]?\s*\d+",
    ),
    "institution": (
        r"(?:type|kind|which|tarah|प्रकार).{0,30}(?:colleges?|institut)",
        r"\b(?:government|private|aided|unaided|autonomous)\b.{0,40}(?:college|institut)",
    ),
    "count": (
        r"(?:how many|कितने|किती|kitne|kiti)\s+(?:students?|विद्यार्थ|छात्र)",
        r"\b\d+\s+(?:students?|candidates?|scholars?)\b",
    ),
}
PATTERNS = {k: (re.compile(p), re.compile(a)) for k, (p, a) in PATTERNS.items()}

# Normalize common administrative terms without using translated values as filters.
ALIASES = {
    r"\binternet of things\b": {"iot"},
    r"\bartificial intelligence\b": {"ai"},
    r"\bdata science\b": {"ds"},
    r"disabil|disabled": {"disable", "disability"},
    r"\bst\b": {"scheduled", "tribe"},
    r"\bsc\b": {"scheduled", "caste"},
    r"\bvjnt\b": {"vimukta", "nomadic"},
    r"\bsbc\b": {"special", "backward"},
    r"बोर्ड|मंडल": {"board"},
    r"विभागीय": {"divisional"},
    r"ex[ -]?service": {"exservice", "servicemen"},
    r"\bupload(?:ing|ed)?\b": {"upload"},
    r"\bscann(?:ed|ing)\b": {"scan"},
    r"bachch|बच्च": {"children"},
}
NOISE = {
    "mmcoe",
    "mahadbt",
    "lab",
    "room",
    "number",
    "scholarship",
    "college",
    "hai",
    "mein",
    "kya",
    "var",
    "par",
    "sathi",
    "chya",
    "the",
    "education",
    "limit",
    "income",
    "percentage",
    "percent",
    "device",
    "group",
    "tarah",
}


def reorder(svc, query, english, positions, context=True):
    text, q = view(query, english)
    fields = {k: rx for k, (p, rx) in PATTERNS.items() if p.search(text)}
    if not fields:
        return positions
    q -= NOISE
    for rx, terms in ALIASES.items():
        if re.search(rx, text):
            q.update(terms)
    if not q:
        return positions
    best = None
    tied = False
    for rank, i in enumerate(positions[:320]):
        version = svc.versions[i]
        section = svc.sections[i]
        if svc.authorities[version] == "MAHADBT" and section not in SCHEME_SECTIONS:
            continue
        body = svc.normal[i]
        hits = q & svc.body_words[i]
        title = q & (svc.headings[version] | svc.labels[version]) if context else set()
        if not hits and not title:
            continue
        for field, rx in fields.items():
            match = rx.search(body)
            if not match:
                continue
            if field == "category":
                value = re.search(r"\d+", rx.search(text)[0])[0]
                if not any(
                    re.search(r"\d+", m[0])[0] == value for m in rx.finditer(body)
                ):
                    continue
            score = 2 * len(hits) + 3 * len(title) + len(title | hits)
            if field == "location":
                # One equipment inventory can list many rooms. Prefer the local lab name.
                score += 5 * max(
                    len(
                        q
                        & set(
                            re.findall(
                                r"[a-z]+", body[max(0, m.start() - 45) : m.start()]
                            )
                        )
                    )
                    for m in rx.finditer(body)
                )
            candidate = (score, -rank, i)
            if best is None or candidate > best:
                best = candidate
                tied = False
            elif (
                score == best[0]
                and svc.versions[best[2]] != version
                and body == svc.normal[best[2]]
            ):
                # Identical wording across versions cannot establish provenance.
                tied = True
    if tied or not best or best[0] < 4 or best[2] in positions[:5]:
        return positions
    chosen = best[2]
    return positions[:4] + [chosen] + [i for i in positions[4:] if i != chosen]


class FieldSelector(Transfer):
    def order(
        self, ids, meaning, terms, wants, docscores, record, english, extra, directory
    ):
        trace = {}
        pkg, info, pool = super().order(
            ids, meaning, terms, wants, docscores, trace, english, extra, directory
        )
        if record is not None:
            record.update(trace)
        if not ids or directory or not trace.get("unique"):
            return pkg, info, pool
        req = _ACTIVE.get()
        order = reorder(self, req.query, english, trace["unique"])
        if order == trace["unique"]:
            return pkg, info, pool
        items = select_passages(
            [self.base.spans[i] for i in order[:24]], meaning.profile
        )
        if any(
            blocked(c.evidence) or not allowed(c.evidence, req, meaning.profile)
            for c in items
        ):
            raise ValueError("Invalid window scope")
        if record is not None:
            record["unique"] = order
        return EvidencePackage(pkg.availability, pkg.documents, items), info, pool

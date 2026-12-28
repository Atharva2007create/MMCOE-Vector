"""Private Stage 3 reranking within the screened, deduplicated Focus pool."""

import re

from app.knowledge.document_evidence import EvidencePackage
from bounded_selection import blocked
from clause_selection import SCHEME_SECTIONS
from focus_selector import _ACTIVE, Focus, view
from passage_choice import allowed
from selection import select_passages

# Request field and the corresponding shape of the answer, not a value.
FIELDS = (
    (r"\bram\b|रैम|रॅम", r"\d+\s*[gm]b\s+ram\b"),
    (r"\bhours?\b|घंट|तास", r"\d+\s*(?:hr|hour)s?\b"),
    (
        r"(?:what|which) year|(?:किस|कौन|कोणत|कुठ).{0,14}(?:वर्ष|साल)",
        r"\b[a-z]+\s+(?:19|20)\d{2}\b",
    ),
    (
        r"(?:which|what|kis|किस|कोणत\w*)\s+(?:government|sarkar|सरकार|शासन)",
        r"\bgovernment of\b",
    ),
    (r"percent|टक्क|प्रतिशत", r"\d+\s*%"),
    (r"\bamount\b|राशि|रक्कम|rakkam|कितने रुपये", r"(?:rs\.?|₹)\s*\d"),
)
FIELDS = tuple((re.compile(a), re.compile(b)) for a, b in FIELDS)
SECTIONS = {
    "vision": r"\bvision\b|दृष्टि|दृष्टी",
    "mission": r"\bmission\b|ध्येय",
    "eligibility": r"eligib|applicab|holder|entitled|पात्र|चाहिए|chahiye",
    "benefits": r"benefit|amount|allowance|लाभ|भत्ता",
}
# Lexical hints only. Explicit filters and source eligibility stay upstream.
HINTS = {
    "ram": r"रैम|रॅम",
    "telecommunication": r"दूरसंचार",
    "electrical": r"विद्युत",
    "industry": r"उद्योग|औद्योगिक",
    "lecture": r"व्याख्यान",
    "expert": r"विशेषज्ञ|तज्ज्ञ",
    "generation": r"पीढ़ी|पिढी",
    "choose": r"chun[n]?e|चुन|निवड",
    "path": r"raasta|rasta|मार्ग",
}


def score(terms, section, title, body, words, fields, headings):
    context = terms & title
    found = (terms & words) - headings
    label = section in headings
    shaped = any(rx.search(body) for rx in fields)
    # Avoid promoting navigation lists, generic labels and isolated years.
    if not (found or context):
        return 0
    if section in ("benefits", "eligibility"):
        if not label or not shaped or len(context) < 2:
            return 0
    elif not label and not shaped:
        return 0
    if not label and not context and len(found) < 2:
        return 0
    return (
        5 * label
        + 4 * shaped
        + 2 * len(context)
        + 2 * len(found)
        + len(context | found)
        + len(context) / max(1, len(title))
    )


class Transfer(Focus):
    """Preserve four leading windows and consider one challenger for fifth."""

    def order(
        self, ids, meaning, terms, wants, docscores, record, english, extra, directory
    ):
        trace = {}
        package, info, pool = super().order(
            ids, meaning, terms, wants, docscores, trace, english, extra, directory
        )
        if record is not None:
            record.update(trace)
        if directory or not ids or not trace.get("unique"):
            return package, info, pool
        request = _ACTIVE.get()
        text, q = view(request.query, english)
        fields = [rx for p, rx in FIELDS if p.search(text)]
        headings = {s for s, p in SECTIONS.items() if re.search(p, text)}
        if not fields and not headings:
            return package, info, pool
        q.update(k for k, p in HINTS.items() if re.search(p, text))
        q.update(re.findall(r"\b(?:sc|st|tc|obc|ews|sbc)\b", text))
        if "entrepreneurship" in q:
            q.add("entrepreneur")
        if "calendar" in q:
            q.add("calender")
        if "generation" in q:
            q.add("gen")
        q = q - {"mmcoe", "mahadbt", "cet", "jee"}
        positions = trace["unique"]
        spans = self.base.spans
        matches = []
        for i in positions[:320]:
            v = self.versions[i]
            # Scheme navigation and directory links can repeat every subject.
            if self.authorities[v] == "MAHADBT" and self.sections[i] not in (
                SCHEME_SECTIONS & headings
            ):
                continue
            title = self.headings[v] | self.labels[v]
            value = score(
                q,
                self.sections[i],
                title,
                self.normal[i],
                self.body_words[i],
                fields,
                headings,
            )
            if value and self.sections_words[i] & q:
                value += 4
            if value >= 10:
                matches.append((value, i))
        if not matches:
            return package, info, pool
        _, best = max(matches, key=lambda x: x[0])
        if best in positions[:5]:
            return package, info, pool
        ordered = positions[:4] + [best] + [i for i in positions[4:] if i != best]
        selected = select_passages([spans[i] for i in ordered[:24]], meaning.profile)
        if any(
            blocked(x.evidence) or not allowed(x.evidence, request, meaning.profile)
            for x in selected
        ):
            raise ValueError("Invalid passage scope")
        if record is not None:
            record["unique"] = ordered
        return (
            EvidencePackage(package.availability, package.documents, selected),
            info,
            pool,
        )

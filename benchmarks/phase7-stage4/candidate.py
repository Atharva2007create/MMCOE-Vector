"""Offline Stage 4 experiment. Never imported by the application."""

import re
from urllib.parse import unquote, urlsplit

from app.chat.document_support import DEPARTMENT_LABELS, compatible_academic_year
from app.chat.language import Detected, detect
from app.chat.service import INJECTION, PRIVATE, SOURCE_LOCATION
from paired import rc


def classify(query, *, refine=False):
    base = detect(query)
    lang = base.language
    s = query.casefold()
    if lang in ("und", "en"):
        if re.search(
            r"हाजिरी|मेरी|दिखाइए|मैं\s|कर दो|\b(?:meri|apne|bhool|dikhao|nahi|sakte|karu)\b",
            s,
        ):
            lang = "hi"
        elif re.search(r"उपस्थिती|नोंदव|द्या|होतो|मी\s", s):
            lang = "mr"
        else:
            return base
    if base.script == "latin":
        # A title such as "About ..." is a noun phrase, not English request syntax.
        if base.language != lang or (
            re.search(r"\b(?:cha|chi|ka|ki)\b.*\b(?:kuthe|kahan)\b", s)
            and not re.search(r"\b(?:where|what|please|tell|show)\b", s)
        ):
            return Detected(lang, base.script, "roman-" + lang)
        return base
    if base.script == "devanagari":
        return Detected(lang, base.script, "native-" + lang)
    # Distinguish embedded technical names from English framing or a second clause.
    native_frame = re.search(r"कृपया|आधिकारिक|यासाठी|याबद्दल|पृष्ठ|अधिकृत", s)
    english_frame = re.search(
        r"^\s*(?:for|where|what|please|could|can|how|i|tell|show|which)\b|\b(?:i need|could you|can you|tell me|please)\b",
        s,
    )
    if refine and re.match(
        r"^\s*(?:is|are|do|does|will|would|has|have|should|could|may)\b", s
    ):
        english_frame = True
    form = "native" if native_frame and not english_frame else "mixed"
    return Detected(lang, base.script, form + "-" + lang)


def tokens(value):
    return set(re.findall(r"[a-z0-9]{2,}", value.casefold())) - {
        "the",
        "in",
        "and",
        "for",
        "of",
        "on",
        "which",
        "where",
        "what",
        "official",
        "page",
        "published",
        "resource",
        "called",
        "link",
        "mmcoe",
        "ka",
        "ki",
        "hai",
        "cha",
        "kuthe",
        "kahan",
        "adhikrut",
        "mujhe",
        "sanga",
        "bataye",
        "tell",
        "me",
        "please",
        "to",
        "this",
        "document",
        "information",
        "about",
    }


def score(c, p, terms, refine=False):
    path = unquote(urlsplit(c.url).path).casefold()
    label = re.sub(r"[-_/]+", " ", path + " " + c.title.casefold())
    if p.year and c.academic_year and c.academic_year != p.year:
        return None
    if (
        p.route
        and p.route.startswith("CAP")
        and re.search(r"\bdse\b|lateral entry", label)
    ):
        return None
    if not path.strip("/") or (p.year and not compatible_academic_year(c, p.year)):
        return None
    dept = re.search(r"/departments/([^/]+)", path)
    if len(p.branches) == 1 and dept:
        pattern = DEPARTMENT_LABELS.get(p.branches[0])
        if pattern and not re.search(pattern, dept[1].replace("-", " ")):
            return None
    for name, rx in [
        ("MBA", r"\bmba\b"),
        ("M.Tech", r"\bm\s*tech\b"),
        ("B.Tech", r"\bb\s*tech\b"),
    ]:
        if (
            p.programme == name
            and any(
                re.search(other, label)
                for other in [r"\bmba\b", r"\bm\s*tech\b", r"\bb\s*tech\b"]
                if other != rx
            )
            and not re.search(rx, label)
        ):
            return None
    if (
        p.route
        and p.route.startswith("DSE")
        and not re.search(r"\bdse\b|second year|lateral entry", label)
    ):
        return None
    matched = terms & tokens(label + " " + (c.section or ""))
    if not matched or (len(terms) >= 4 and len(matched) < 2):
        return None
    weight = len(matched)
    if refine:
        # Prefer explicit section and title references over incidental URL words.
        section = tokens(c.section or "")
        title = tokens(c.title)
        weight += 2 * len(terms & section) + len(terms & title)
        if section and section <= terms:
            weight += 2
    return weight, dept[1] if dept else ""


def window(body, terms, refine=False):
    if INJECTION.search(body):
        return ""
    lines = body.splitlines()

    def safe(s):
        return bool(s.strip()) and not (
            PRIVATE.search(s) or INJECTION.search(s) or "://" in s
        )

    # Avoid cutting context from short, safe rows and tables.
    if (
        refine
        and len(body) <= 710
        and all(safe(line) for line in lines if line.strip())
    ):
        return body
    candidates = [
        (len(tokens(line) & terms), -i) for i, line in enumerate(lines) if safe(line)
    ]
    if not candidates:
        return ""
    _, neg = max(candidates)
    pos = -neg
    start = (
        pos - 1 if pos and safe(lines[pos - 1]) and len(lines[pos - 1]) < 120 else pos
    )
    out = []
    for line in lines[start : start + 10]:
        if not safe(line) or len("\n".join(out + [line])) > 710:
            break
        out.append(line)
    return "\n".join(out) if len(out) > pos - start else ""


class Candidate(rc.ProductionTrace):
    scope = None
    refine = False

    def documents(self, e, query, topic, p, kind, **kwargs):
        locate = kwargs.get("locate_document") or SOURCE_LOCATION.search(query)
        if not locate or kwargs.get("anchor") or kwargs.get("cap_archive"):
            return super().documents(e, query, topic, p, kind, **kwargs)
        self.scope = p, tokens(e.original_query or query)
        before = len(e.blocks)
        try:
            super().documents(e, query, topic, p, kind, **kwargs)
            if len(e.blocks) > before:
                e.limits.append(
                    "Archive location only. This excerpt does not verify current admission conditions."
                )
        finally:
            self.scope = None

    def lookup(self, evidence, mode, fields, query="", **kwargs):
        if not self.scope or mode == "structured":
            return super().lookup(evidence, mode, fields, query, **kwargs)
        p, terms = self.scope
        kwargs["limit"] = min(20, kwargs.get("limit") or 15)
        rows = super().lookup(evidence, mode, fields, query, **kwargs)
        choices = []
        for row in rows:
            if row.verification in ("SUPERSEDED", "NOT_AVAILABLE"):
                continue
            for c in row.citations:
                rank = score(c, p, terms, self.refine)
                if rank is None:
                    continue
                text = window(row.content or "", terms, self.refine)
                if not text:
                    continue
                choices.append(
                    (
                        rank[0],
                        rank[1],
                        0 if self.refine else len(tokens(text) & terms),
                        row.model_copy(update={"content": text, "citations": [c]}),
                    )
                )
        if not choices:
            return []
        best = max(x[0] for x in choices)
        top = [x for x in choices if x[0] == best]
        if len({x[1] for x in top if x[1]}) > 1:
            return []
        return [x[3] for x in sorted(top, key=lambda t: -t[2])]


class SectionCandidate(Candidate):
    refine = True


def refined_form(query):
    return classify(query, refine=True)

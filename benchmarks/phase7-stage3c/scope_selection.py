"""Offline applicability checks on the frozen local retriever. No model or fixture dependency."""

import re
from collections import defaultdict
from datetime import date
from urllib.parse import urlsplit

from app.knowledge.common import search_form
from app.knowledge.disclosure import restricted_passage
from app.knowledge.retrieval_catalogue import RankedVersion, words
from selection import select_passages

YEAR = re.compile(r"(?<!\d)(20\d{2})(?!\d)")
DAY = re.compile(r"(?<!\d)([0-3]?\d)[./-]([01]?\d)[./-](20\d\d)(?!\d)")
# Portal year belongs to a verified authority host. File names, body years and query strings
# cannot establish which archive the user requested.
PORTAL = re.compile(r"([a-z]+)(20\d{2})\.mahacet\.org(?:\.in)?")
OBJECTIVE = re.compile(r"\b(?:peos?|objectives?|uddisht\w*|uddesh\w*)\b|उद्दिष्ट|उद्देश्य")
DEADLINE = re.compile(r"\b(?:deadline|last date|final date|closing date)\b|अंतिम (?:मुदत|तारीख|तिथि)")
ROSTER = re.compile(
    r"student(?:'s|’s)?\s*(?:/\s*faculty\s*)?(?:members?(?!s?\s+are\b)|convener|coordinator|name)|"
    r"\b(?:cgpa|sgpa|roll\s*(?:no|number)|rank\s*[:#]?\s*\d+)\b",
    re.I,
)


def safe(span):
    src = span.source
    return (
        span.row.verification not in {"WITHHELD", "CONFLICTING"}
        and not ROSTER.search(span.row.content)
        and not restricted_passage(span.row.content, src.url)
        and not restricted_passage(span.quote, src.url)
        and not restricted_passage(src.title, src.url)
        and not restricted_passage(src.section or "", src.url)
    )


def eligible(span, years, college_only=False):
    """An eligible retrieval reference still requires a separate factual review."""
    if not safe(span):
        return False
    src = span.source
    if college_only and src.source != "MMCOE":
        return False
    if not years:
        return True
    if src.academic_year and src.academic_year not in years:
        return False
    if src.source != "MMCOE":
        return True
    # Every MMCOE academic year is checked independently. Never backfill an absent year.
    return (
        len(years) == 1
        and span.row.verification == "VERIFIED"
        and src.academic_year == span.row.academic_year == years[0]
        and urlsplit(src.url).hostname in {"mmcoe.edu.in", "www.mmcoe.edu.in"}
    )


def portal(span):
    src = span.source
    url = urlsplit(src.url)
    if src.source == "MAHA_CET" and url.scheme == "https":
        return PORTAL.fullmatch(url.hostname or "")
    return None


def dates(text):
    for m in DAY.finditer(search_form(text)):
        d, month, y = map(int, m.groups())
        try:
            yield date(y, month, d)
        except ValueError:
            continue


def deadline_evidence(staged):
    """Require an event date cross-referenced by a deadline column and notice prose."""
    structured = defaultdict(list)
    prose = defaultdict(list)
    for s in staged:
        text = search_form(s.quote)
        if s.source.table_no is not None:
            for field in text.split(";"):
                if re.search(
                    r"deadline|closing date|last date|अ[णं\s]{1,5}तम|अंतिम", field
                ) and not re.search(r"upload|अपलोड", field):
                    for day in dates(field):
                        structured[day].append(s)
        else:
            # Flattened table rows often reappear as body text. Require one event
            # in a deadline sentence, excluding the cover date and unrelated columns.
            for clause in re.split(r"(?<=[.।])\s+|\n", text):
                values = list(dates(clause))
                if (
                    len(values) == 1
                    and re.search(
                        r"\b(?:ends?|closes?|deadline|last date|closing date)\b|अ[शंण\s]{1,5}तम|अंतिम",
                        clause,
                    )
                    and not re.search(r"\b(?:issued|uploaded)\b|अपलोड", clause)
                ):
                    prose[values[0]].append(s)
    # Keep separate alternatives for clarification. A notice issue date alone is insufficient.
    groups = [(prose[day][0], rows[0]) for day, rows in structured.items() if day in prose]
    if len(structured) > 1:
        alternatives = [s for group in groups for s in group]
        alternatives.extend(rows[0] for day, rows in structured.items() if not prose[day])
        return alternatives, "clarify_programme"
    if not groups:
        return [], "date_unresolved"
    return [*groups[0]], "date_candidate"


def department_sections(meaning, pool, sections):
    branches = meaning.explicit.get("branches", ())
    if len(branches) != 1 or not OBJECTIVE.search(search_form(meaning.original)):
        return []
    branch = set(words(branches[0]))
    if not branch:
        return []
    versions = dict.fromkeys(
        s.source.version
        for s in pool
        if s.source.source == "MMCOE"
        and branch <= set(words(urlsplit(s.source.url).path.replace("-", " ")))
    )
    result = []
    for v in list(versions)[:3]:
        for span in sections.get(v, ()):
            if (
                span.source.version == v
                and span.source.source == "MMCOE"
                and OBJECTIVE.search(search_form(span.source.section or ""))
                and eligible(span, meaning.years)
            ):
                result.append(span)
                if len(result) == 8:
                    return result
    return result


def contextual_matches(pool, meaning):
    """Prefer a joint field and subject match in original text over broad title similarity."""
    normalized = search_form(meaning.canonical)
    terms = set(words(normalized))
    if "curriculum" in normalized:
        terms.update(words("syllabus"))
    years = set(YEAR.findall(normalized))
    # Calendar-specific navigation must be anchored in the page, never an unrelated date.
    locator = bool(
        re.search(r"\b(?:archive|archived|link|version|download|megabytes?|kb|mb)\b", normalized)
    )
    quantity = bool(re.search(r"\b(?:kiti|how many|how much)\b|किती|कितने", normalized))
    contact = bool(re.search(r"\b(?:contact|helpdesk|helpline)\b", normalized))
    candidates = []
    for i, s in enumerate(pool):
        src = s.source
        heading = search_form(
            " ".join([src.title, src.section or "", urlsplit(src.url).path.replace("-", " ")])
        )
        body = search_form(s.quote)
        title_terms = set(words(heading))
        body_terms = set(words(body))
        subject = terms & title_terms & body_terms
        signal = 0
        if (
            locator
            and len(years) == 1
            and years <= set(YEAR.findall(heading))
            and years <= set(YEAR.findall(body))
        ):
            if re.search(r"\b(?:pdf|link|download|view|mb|kb)\b", body):
                signal = len(subject) + len(terms & body_terms)
                if re.search(r"\b(?:megabytes?|mb)\b", normalized):
                    signal = (
                        signal + len(terms & title_terms) if re.search(r"\d\s*mb\b", body) else 0
                    )
        if (
            contact
            and re.search(r"\b(?:contact|helpdesk|helpline)\b", heading)
            and re.search(r"\b(?:help\s*desk|help\s*line)\b", body)
        ):
            # A heading is stronger than a later reference in payment instructions.
            leading = bool(re.match(r"^(?:\w+\s+){0,3}(?:help\s*desk|help\s*line)\b", body))
            signal = max(signal, len(terms & title_terms) + len(terms & body_terms) + 3 * leading)
        if quantity and len(re.findall(r"(?<![\d./-])\d{1,5}(?![\d./-])", body)) >= 2:
            signal = max(signal, len({t for t in subject if t.isalpha() and len(t) >= 4}))
        if meaning.concepts and any(
            concept in heading and concept in body for concept in meaning.concepts
        ):
            signal = max(signal, len(subject))
        if signal:
            candidates.append((-signal, i, s))
    return [s for _, _, s in sorted(candidates)[:3]]


def scoped(meaning, spans, docs, sections):
    text = search_form(meaning.canonical)
    college_only = bool(re.search(r"\bmmcoe\b", text)) and bool(meaning.years)
    pool = [s for s in spans if eligible(s, meaning.years, college_only)]
    live = {s.source.version for s in pool}
    docs = [doc for doc in docs if doc.id in live]
    front = []
    status = "candidate"
    year = set(YEAR.findall(text))
    portal_request = re.search(r"\b(?:portal|archive|archived)\b", text) and (
        re.search(r"\b(?:maharashtra|cet|mahacet)\b", text)
        or "CAP" in meaning.explicit.get("route", "")
    )
    if len(year) == 1 and portal_request:
        route = meaning.explicit.get("route", "").casefold().split()

        def matches(s):
            match = portal(s)
            return (
                match
                and match[2] in year
                and (not route or route[0] == "cap" or match[1] == route[0])
            )

        pool = [s for s in pool if matches(s)]
        docs = [doc for doc in docs if doc.id in {s.source.version for s in pool}]
        if not pool:
            status = "portal_unavailable"
        else:
            terms = set(words(text))
            front = sorted(pool, key=lambda s: -len(terms.intersection(words(s.quote))))[:3]
            status = "portal_candidate"
    elif pool and DEADLINE.search(text):
        version = pool[0].source.version
        front, status = deadline_evidence([s for s in pool if s.source.version == version])
    else:
        front = department_sections(meaning, pool, sections)
        if front:
            status = "section_candidate"
        elif pool:
            front = contextual_matches(pool, meaning)
    unique = {s.key: s for s in [*front, *pool]}
    ranked = list(unique.values())
    by_id = {d.id: d for d in docs}
    preferred = {}
    for s in front:
        v = s.source.version
        preferred[v] = by_id.get(v, RankedVersion(v, s.source.url, 0.0, 0.0, 1))
    documents = list({**preferred, **by_id}.values())[:30]
    return (
        documents,
        select_passages(ranked, meaning),
        ranked,
        status if ranked else "no_verified_evidence",
    )

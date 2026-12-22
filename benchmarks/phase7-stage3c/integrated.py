"""Non-public retrieval candidate. Search receives official windows and a request only."""

import re
from collections import Counter, defaultdict
from dataclasses import replace
from math import log
from urllib.parse import urlsplit

import numpy as np
from app.knowledge.common import search_form
from app.knowledge.disclosure import restricted_passage
from app.knowledge.document_evidence import EvidencePackage
from app.knowledge.documentary import Passage
from app.knowledge.execution import execute_read
from app.knowledge.regulatory_evidence import RegulatoryScope, verified_fee_rows
from app.knowledge.retrieval import requires_confirmation
from app.knowledge.retrieval_catalogue import RankedVersion
from concepts import tokens, understand
from full_confirmation import PRIVATE
from scope_selection import DEADLINE, OBJECTIVE, scoped
from selection import select_passages
from supplement import permit


def bounded_clause(s, start, end):
    content = s.quote[start:end].rstrip()
    src = s.source
    if (
        not content
        or PRIVATE.search(
            " ".join([src.title, src.section or "", src.url, src.resolved_url, content])
        )
        or restricted_passage(content, src.url)
    ):
        return None
    if re.search(
        r"\b(?:mr|mrs|dr|prof|ms)\.|\b(?:name|mobile|email|address|roll)\s*:|@", content, re.I
    ):
        return None
    row = s.row.model_copy(
        update={
            "content": content,
            "record": {
                "document_id": s.row.record["document_id"],
                "original_start": s.start + start,
                "original_end": s.start + start + len(content),
            },
        }
    )
    clean = Passage(row, 0, len(content))
    if permit(clean):
        return clean, src.title + "\nPassage: " + content
    return None


def safe_excerpt(s, context):
    """Allow clean notice prose and an independently checkable prefix before a contact block."""
    src = s.source
    if not src.active or not permit(s):
        return None
    host = urlsplit(src.url).hostname or ""
    if src.table_no is not None:
        # Only a closed set of non-personal field headers. Never expose a free-form Name column.
        if (
            src.source == "MAHA_CET"
            and host == "cetcell.mahacet.org"
            and "helpdesk" in src.title.lower()
        ):
            fields = s.quote.split(";")
            if not all(
                re.fullmatch(
                    r"\s*(?:sr\.?\s*no\.?|department|course name|programme name)\s*:\s*[\w .()&/,-]+\s*",
                    item,
                    re.I,
                )
                for item in fields
            ):
                return None
            if PRIVATE.search(
                re.sub(r"\b(?:course|programme) name:", "Subject:", context, flags=re.I)
            ) or PRIVATE.search(src.url):
                return None
            if s.quote != s.row.content:
                return None
            return s, context
        return None
    if (
        src.source == "MAHA_CET"
        and host.endswith(".blob.core.windows.net")
        and "brochure" in src.title.lower()
    ):
        # Keep just the continuous list of programmes after the official cover contact block.
        pos = re.search(r"(?im)^information brochure\s*$", s.quote)
        if pos and re.search(r"(?i)academic year", s.quote[pos.start() :]):
            return bounded_clause(s, pos.start(), len(s.quote))
    if src.source == "NTA_JEE" and host == "jeemain.nta.nic.in" and "contact" in src.title.lower():
        sep = re.search(r"(?im)^Name\s*$", s.quote)
        if sep and "helpdesk" in s.quote[: sep.start()].lower():
            return bounded_clause(s, 0, sep.start())
    if (
        src.source == "MMCOE"
        and host in {"mmcoe.edu.in", "www.mmcoe.edu.in"}
        and "grievance" in src.title.lower()
    ):
        pos = re.search(r"(?im)^office order\s*$", s.quote)
        if pos:
            stop = re.search(
                r"(?im)^\s*(?:sr\.?|name|dr\.?|prof\.?|mr\.?|ms\.?)\s", s.quote[pos.start() :]
            )
            return bounded_clause(
                s, pos.start(), pos.start() + stop.start() if stop else len(s.quote)
            )
    if src.source == "MAHA_CET" and re.fullmatch(r"(?:[a-z0-9-]+\.)*mahacet\.org(?:\.in)?", host):
        # A schedule whose title describes a milestone is distinct from an actual list.
        if not re.search(r"\b(?:schedule|timetable|time table)\b", src.title, re.I):
            return None
        if not re.search(
            r"\b(?:shall|should|must|candidates|application|verification|admission|registration)\b",
            s.quote,
            re.I,
        ):
            return None
        if PRIVATE.search(" ".join([s.row.content, src.section or "", src.url, src.resolved_url])):
            return None
        if PRIVATE.search(re.sub(r"\bmerit list\b", "", src.title, flags=re.I)):
            return None
        return s, context
    if (
        src.source == "NTA_JEE"
        and host in {"jeemain.nta.nic.in", "cdnbbsr.s3waas.gov.in"}
        and re.search(r"\bFAQs?\b", src.title, re.I)
    ):
        # No mixed parent body, address, telephone field or diagnostic metadata reaches the package.
        boundary = re.search(
            r"\b(?:for (?:any )?assistance|call (?:the )?\w+ helpline|contact (?:us|the helpline))\b",
            s.quote,
            re.I,
        )
        if not boundary:
            return None
        prefix = s.quote[: boundary.start()].rstrip()
        if len(prefix.split()) < 12 or prefix[-1] not in ".?!।":
            return None
        return bounded_clause(s, 0, len(prefix))
    return None


def prepare(entries, mask):
    active = set(mask)
    for i, (s, v) in enumerate(entries):
        if i in active:
            yield i, s, v
        else:
            cleaned = safe_excerpt(s, v)
            if cleaned:
                yield i, *cleaned


def fee_route(intent, request):
    p = intent.profile
    f = request.filters
    t = set(intent.terms) | set(intent.concepts)
    raw = search_form(request.query)
    official = "fra" in t or "regulator" in t or f.source == "MAHA_FRA"
    if not official or f.source not in (None, "MAHA_FRA"):
        return None
    if re.search(
        r"\b(?:rules?|policy|procedure|complaint|regulations?|grievance)\b|नियम|तक्रार|प्रक्रिया", raw
    ):
        return None
    if not (
        request.document_first
        or t
        & {
            "fee",
            "report",
            "approved",
            "record",
            "row",
            "decision",
            "revision",
            "amount",
            "table",
            "total",
            "link",
            "date",
            "tuition",
        }
    ):
        return None
    codes = re.findall(r"\b(?:en)?0?(\d{4})\b", raw)
    if any(k != "6156" and not k.startswith("20") for k in codes) or (
        re.search(r"\ben\d{4,}\b", raw) and "en6156" not in raw
    ):
        return "institution_unavailable"
    if (
        t & {"quota", "category"}
        or f.quota
        or f.category
        or p.explicit.get("category")
        or re.search(r"\b(?:obc|sc|st|nt|vjnt|tfws|ews|sebc|management quota|nri)\b", raw)
    ):
        return "category_unavailable"
    years = p.years
    if f.academic_year:
        if years and years != (f.academic_year,):
            return "scope_conflict"
        years = (f.academic_year,)
    programmes = set()
    if "mtech" in t:
        programmes.add("M.Tech")
    if "btech" in t or "first" in t and "engineering" in t:
        programmes.add("B.Tech")
    if "mba" in t:
        programmes.add("MBA")
    if re.search(r"\bM\.?E\.?(?=\s|$)", request.query):
        programmes.add("M.Tech")
    if re.search(r"\bB\.?E\.?(?=\s|$)", request.query):
        programmes.add("B.Tech")
    if f.programme:
        programmes.add(f.programme)
    if p.explicit.get("programme") in {"B.Tech", "M.Tech", "MBA"}:
        programmes.add(p.explicit["programme"])
    if len(years) != 1 or len(programmes) != 1:
        return "clarification_required"
    return RegulatoryScope(years, next(iter(programmes)))


class Sparse:
    def __init__(self, items):
        self.count = len(items)
        postings = defaultdict(list)
        for i, termset in enumerate(items):
            for term in termset:
                postings[term].append(i)
        self.data = {t: np.asarray(ids, dtype=np.int32) for t, ids in postings.items()}

    def score(self, intent):
        sums = np.zeros(self.count, dtype=np.float32)
        denominator = 0
        for t in dict.fromkeys(intent.terms + intent.concepts):
            if t not in self.data:
                continue
            ids = self.data[t]
            weight = min(4.5, log(1 + self.count / len(ids))) ** 0.72
            if t not in intent.terms:
                weight *= 0.5
            if t.isdigit() or t in {
                "examination",
                "year",
                "admission",
                "available",
                "applicant",
                "scheme",
            }:
                weight *= 0.5
            sums[ids] += weight
            denominator += weight
        return sums / (denominator or 1.0)


def family(s):
    src = s.source
    text = src.section or ""
    if (
        src.source == "MAHADBT"
        and len(text) > 15
        and re.search(
            r"fee|scheme|yoja?na|scholarship|reimbursement|शिष्यवृत्ती|योजना|freeship", text, re.I
        )
    ):
        return text
    return ""


def best(scores, n):
    # Stable top-k with deterministic ties across process restarts.
    return np.argsort(-scores, kind="stable")[:n].tolist()


class Integrated:
    def __init__(self, engine, entries, matrix, mask, encoder, clean_vectors=None):
        self.engine = engine
        self.encoder = encoder
        self.spans = []
        offsets = []
        headings = defaultdict(Counter)
        titles = {}
        sections = []
        self.groups = defaultdict(list)
        body = []
        self.restored = 0
        self.sources = defaultdict(list)
        self.original = defaultdict(list)
        self.safe_clips = 0
        self.no_dense = []
        for i, s, v in prepare(entries, mask):
            k = len(self.spans)
            self.spans.append(s)
            offsets.append(i)
            if s is not entries[i][0]:
                # Never retrieve on a representation of the removed contact text.
                self.safe_clips += 1
                self.no_dense.append(k)
            src = s.source
            self.sources[src.source].append(k)
            self.groups[src.version].append(k)
            self.original[src.version].append(s)
            if label := family(s):
                headings[src.version][label] += 1
            titles[src.version] = " ".join(
                [
                    src.title,
                    src.academic_year or "",
                    str(src.examination_year or ""),
                    urlsplit(src.url).path.replace("-", " "),
                ]
            )
            sections.append(set(tokens(src.section or "")))
            body.append(set(tokens(s.quote)))
        self.restored = len(self.spans) - len(mask)
        self.matrix = matrix[offsets]
        for i in self.no_dense:
            self.matrix[i] = clean_vectors[offsets[i]] if clean_vectors is not None else 0
        self.body = body
        self.sections = Sparse(sections)
        self.postings = Sparse(body)
        self.versions = list(titles)
        self.ids = {v: i for i, v in enumerate(self.versions)}
        self.version = np.array([self.ids[s.source.version] for s in self.spans])
        self.title = []
        for v, label in titles.items():
            if v in headings:
                ranked = headings[v].most_common(2)
                if len(ranked) == 1 or ranked[0][1] > ranked[1][1]:
                    label += " " + ranked[0][0]
            self.title.append(set(tokens(label)))
        self.names = Sparse(self.title)
        self.groups = {v: np.array(g, dtype=np.int32) for v, g in self.groups.items()}
        self.text = [search_form(s.quote) for s in self.spans]
        self.year = {}
        for i, s in enumerate(self.spans):
            self.year.setdefault(s.source.academic_year, []).append(i)

    def relevance(self, i, t):
        b = self.body[i]
        raw = self.text[i]
        bonus = 0.0
        if t & {"duration", "minute", "time", "hour"} and re.search(
            r"\d+\s*(?:minutes?|mins?|hours?)", raw
        ):
            bonus += 0.20
        if t & {"percent", "relaxation", "minimum", "attendance", "mark"} and "%" in raw:
            bonus += 0.14
        if t & {"date", "deadline", "correction", "establish", "extension"} and re.search(
            r"\b20\d\d\b|\d[./-]\d", raw
        ):
            bonus += 0.09
        if t & {"date", "deadline", "correction"} and re.search(
            r"\b\d{1,2}(?:th|rd|st|nd)\b|\d[./-]\d", raw
        ):
            bonus += 0.12
        if t & {
            "number",
            "quota",
            "fresher",
            "total",
            "amount",
            "participant",
            "team",
            "project",
            "capacity",
        } and re.search(r"\b\d{2,5}\b", raw):
            bonus += 0.10
        if t & {
            "citizenship",
            "nationality",
            "domicile",
            "permission",
            "permit",
            "prohibit",
            "negative",
            "refund",
            "register",
            "required",
            "mandatory",
            "eligible",
            "quota",
            "apply",
            "stipend",
            "outside",
            "allow",
        } and re.search(
            r"\b(?:cannot|should|must|will|not|shall|only|non|mandatory|required|ineligible|no)\b",
            raw,
        ):
            bonus += 0.12
        if "unit" in t and re.search(r"\bunit\s*\d", raw):
            bonus += 0.15
        if t & {"notice", "download", "correction", "link", "archive"} and re.search(
            r"\b(?:download|notice|link|accessible|mb|kb)\b", raw
        ):
            bonus += 0.11
        if "post" in t and "send" in b:
            bonus += 0.15
        if t & {"duration", "minute"} and "duration" in b:
            bonus += 0.12
        if "venue" in t and "venue" in b:
            bonus += 0.16
        if t & {"route", "admission", "professional"} and "cap" in b:
            bonus += 0.09
        if re.search(r"\b(?:copyright|skip to main|new applicant login)\b", raw):
            bonus -= 0.15
        # Reward clauses matching the requested field, rather than repeated page titles.
        for subject, signals in (
            ({"minute", "duration"}, {"minute", "hour"}),
            ({"physical", "scrutiny"}, {"scrutiny", "physical"}),
            ({"refund"}, {"refund"}),
            ({"nationality"}, {"national", "nationality"}),
            ({"post"}, {"post", "send"}),
            ({"fresher", "fresh"}, {"fresher", "fresh"}),
            ({"attendance", "renewal"}, {"attendance", "renewal"}),
            ({"outside"}, {"outside", "out"}),
            ({"unit", "geometry"}, {"unit", "geometry"}),
            ({"objective"}, {"objective", "peo1", "peo"}),
            ({"approval", "handbook"}, {"handbook"}),
            ({"helpdesk", "helpline"}, {"helpdesk", "helpline"}),
            ({"correction"}, {"correction"}),
            ({"coordinate"}, {"coordinate"}),
            ({"prohibit", "permit"}, {"permit", "prohibit"}),
            ({"oci", "overseas"}, {"oci", "overseas"}),
            ({"incubation"}, {"incubation"}),
            ({"name", "nomenclature"}, {"nomenclature"}),
            ({"pharm", "pharmacy"}, {"pharmacy", "pharm"}),
            ({"stipend"}, {"stipend"}),
        ):
            if t & subject and signals & b:
                bonus += 0.14 * len(signals & b)
        if "nationality" in t and re.search(r"\bindian national\b", raw):
            bonus += 0.32
        if t & {"minute", "duration"} and re.search(
            r"(?:duration|time).{0,65}\d+\s*(?:hours?|minutes?)", raw, re.S
        ):
            bonus += 0.26
        if "post" in t and "send" in t and "post" in b and "send" in b:
            bonus += 0.3
        if "outside" in t and re.search(r"\bout of\b", raw):
            bonus += 0.29
        if (
            t & {"admission", "route", "professional"}
            and t & {"mandatory", "required", "process", "route"}
            and "cap" in b
        ):
            bonus += 0.35
        if t & {"document", "scrutiny", "physical"} and re.search(
            r"\b(?:visit|nearest|report to)\b", raw
        ):
            bonus += 0.18
        if t & {"link", "archive", "download", "mb"} and re.search(
            r"(?:\bpdf\b|accessible version|\d\s*mb\b|https?://)", raw
        ):
            bonus += 0.2
        if t & {"course", "syllabus"} and "mb" in t and re.search(r"\d\s*mb\b", raw):
            bonus += 0.24
        if "helpdesk" in t and "course" in b and "name" in b:
            bonus += 0.18
        if t & {"helpdesk", "helpline", "contact"} and re.match(
            r"^(?:\w+\s+){0,3}help\s*desk\b", raw
        ):
            bonus += 0.32
        if {"duration", "minute"} <= t and "hour" in b and "minute" in b:
            bonus += 0.20
        if "brochure" in t and "brochure" in b and "academic" in b:
            bonus += 0.24
        if (
            t & {"course", "pharmacy", "pharm", "direct"}
            and {"second", "year"} <= t
            and re.search(r"direct second year", raw)
        ):
            bonus += 0.14
        if (
            t & {"date", "deadline", "extension"}
            and t & {"extension", "deadline"}
            and self.spans[i].source.table_no is not None
            and re.search(r"\d{1,2}[.-]\d{1,2}[.-]20\d\d", raw)
        ):
            bonus += 0.12
        if "archive" in t and "view" in b:
            bonus += 0.12
        if "link" in t and len(b) < 10:
            bonus += 0.12
        return bonus

    def __call__(self, request, variant="all"):
        if requires_confirmation(request.query):
            return EvidencePackage("confirmation_required"), {}, []
        if request.mode == "structured" or request.filters.fact_kind:
            return EvidencePackage("structured_lookup_required"), {}, []
        intent = understand(request.query)
        route = fee_route(intent, request)
        if isinstance(route, str):
            return EvidencePackage(route), {"decision": route}, []
        if route:
            result = execute_read(
                self.engine,
                "stage3_verified_fee",
                lambda conn: verified_fee_rows(conn, route, request),
                EvidencePackage("service_unavailable"),
            )
            if any(
                c.evidence.row.verification != "VERIFIED"
                or c.evidence.row.academic_year != route.years[0]
                or c.evidence.source.academic_year != route.years[0]
                or c.evidence.row.programme != route.programme
                for c in result.results
            ):
                return EvidencePackage("scope_unresolved"), {"decision": "row_mismatch"}, []
            return result, {"decision": "exact_row"}, [c.evidence for c in result.results]
        p = intent.profile
        if variant == "raw":
            intent = replace(
                intent, terms=tuple(sorted(p.terms)), concepts=(), normalized=p.original, scope=None
            )
        f = request.filters
        t = set(intent.terms) | set(intent.concepts)
        original, rewrite = self.encoder.encode([p.original, intent.normalized], "query")
        dense = np.maximum(
            np.einsum("ij,j->i", self.matrix, np.array(original, dtype=np.float32)),
            np.einsum("ij,j->i", self.matrix, np.array(rewrite, dtype=np.float32)),
        )
        semantic = np.clip((dense - 0.65) * 4, 0, 1)
        lexical = self.postings.score(intent)
        section = self.sections.score(intent)
        title = self.names.score(intent)
        valid = np.ones(len(dense), dtype=bool)
        if f.model_dump(exclude_defaults=True).keys() - {
            "source",
            "academic_year",
            "examination_year",
            "topic",
            "version",
        }:
            return EvidencePackage("scope_unresolved"), {"decision": "unsupported_filter"}, []
        if f.source:
            valid[:] = False
            valid[self.sources[f.source]] = True
        years = (f.academic_year,) if f.academic_year else p.years
        if p.years and f.academic_year and f.academic_year not in p.years:
            valid[:] = False
        if years:
            for year, ids in self.year.items():
                if year and year not in years:
                    valid[ids] = False
            for i in self.sources["MMCOE"]:
                src = self.spans[i]
                if (
                    src.row.verification != "VERIFIED"
                    or not src.source.academic_year
                    or src.source.academic_year not in years
                ):
                    valid[i] = False
        if request.filters.topic and not request.filters.source:
            from app.knowledge.retrieval import DOCUMENT_AUTHORITIES

            authorities = DOCUMENT_AUTHORITIES.get(request.filters.topic, ())
            if authorities:
                for source, idx in self.sources.items():
                    if source not in authorities:
                        valid[idx] = False
        if f.examination_year or f.version:
            valid &= np.array(
                [
                    (not f.examination_year or s.source.examination_year == f.examination_year)
                    and (not f.version or s.source.version == f.version)
                    for s in self.spans
                ]
            )
        if intent.scope:
            title = title.copy()
            for j, v in enumerate(self.versions):
                if self.spans[self.groups[v][0]].source.source == intent.scope:
                    title[j] += 0.27
        for j, labels in enumerate(self.title):
            if exact := t & {
                "mca",
                "mba",
                "nursing",
                "design",
                "jee",
                "btech",
                "mtech",
                "medical",
                "dental",
                "obc",
                "minority",
                "mechanical",
                "electrical",
                "library",
                "hostel",
                "postgraduate",
            }:
                title[j] += 0.15 * len(labels & exact)
            if t & {"faq", "syllabus", "bulletin", "notice"} & labels:
                title[j] += 0.27
            if any(v in labels and re.fullmatch(r"20\d\d", v) for v in t):
                title[j] += 0.11
            for term in t & {
                "helpdesk",
                "grievance",
                "incubation",
                "handbook",
                "objective",
                "helpline",
                "faq",
                "brochure",
                "syllabus",
                "scholarship",
                "pragati",
                "information",
                "technology",
                "link",
                "contact",
            }:
                if term in labels:
                    title[j] += 0.36
        if variant == "no_metadata":
            title *= 0
        score = 0.54 * semantic + 0.90 * lexical + 0.12 * section + 0.44 * title[self.version]
        score[~valid] = -np.inf
        doc_score = np.full(len(title), -np.inf)
        np.maximum.at(doc_score, self.version, score)
        versions = [self.versions[i] for i in best(doc_score, 30) if np.isfinite(doc_score[i])]
        pool = dict.fromkeys(best(score, 160))
        for view in (dense, lexical):
            for i in best(np.where(valid, view, -np.inf), 80):
                if valid[i]:
                    pool.setdefault(i, None)
        if variant != "global":
            for v in versions[:14]:
                at = self.groups[v]
                for i in best(score[at], 28):
                    pool.setdefault(int(at[i]), None)
                for i in best(lexical[at], 8):
                    pool.setdefault(int(at[i]), None)
        if variant != "global":
            for v in versions[:10]:
                at = self.groups[v]
                if len(at) <= 128:
                    for i in at:
                        pool.setdefault(int(i), None)
        rank = {
            i: float(score[i]) + (self.relevance(i, t) if variant != "no_clause" else 0)
            for i in pool
            if valid[i]
        }
        order = sorted(rank, key=lambda i: -rank[i])
        # A dated notice with a verified pair of fields may be more specific than a
        # generic schedule. Require both a matching academic year and event context.
        if DEADLINE.search(search_form(p.canonical)) and years and "extension" in t:
            for i in order:
                src = self.spans[i].source
                if (
                    src.academic_year in years
                    and "extension" in self.title[self.version[i]]
                    and (not intent.scope or src.source == intent.scope)
                ):
                    order.remove(i)
                    order.insert(0, i)
                    break
        docs = {}
        for i in order:
            s = self.spans[i].source
            docs.setdefault(s.version, RankedVersion(s.version, s.url, rank[i], 0, 1))
        spans = [self.spans[i] for i in order]
        # Retain existing scope gates, in particular archive-year and deadline clarification.
        decision = "candidate"
        ranked = spans
        if (
            DEADLINE.search(search_form(p.canonical))
            or OBJECTIVE.search(search_form(p.original))
            or re.search(r"\b(?:portal|archive|archived)\b", search_form(p.canonical))
            or years
            and "mmcoe" in search_form(p.canonical)
        ):
            docs, results, ranked, decision = scoped(p, spans, list(docs.values()), self.original)
        if decision == "candidate":
            # Global reranking already incorporates field matching. Keep scope-filtered order.
            approved = {id(s) for s in ranked}
            ranked = [s for s in spans if id(s) in approved]
            final = {}
            for s in ranked:
                x = s.source
                final.setdefault(
                    x.version, RankedVersion(x.version, x.url, float(1 / (1 + len(final))), 0, 1)
                )
            docs = list(final.values())[:30]
            if len(intent.parts) > 1 and variant != "global":
                parts = [set(x) for x in intent.parts if len(set(x)) >= 2]
                if len(parts) > 1:
                    extra = []
                    for part in parts:
                        pick = next((s for s in ranked[:40] if part <= set(tokens(s.quote))), None)
                        if pick and pick not in ranked[:3]:
                            extra.append(pick)
                    ranked = ranked[:3] + extra + [s for s in ranked[3:] if s not in extra]
            results = select_passages(ranked, p)
        if decision in {"clarify_programme", "date_unresolved"}:
            results = [replace(x, applicability="scope_unresolved") for x in results]
        if any(not permit(x.evidence) for x in results):
            raise ValueError("Unsafe candidate")
        return (
            EvidencePackage("available" if results else "no_match", docs, results),
            {"decision": decision},
            ranked,
        )

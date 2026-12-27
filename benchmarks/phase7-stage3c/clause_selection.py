"""Private selector for same-version supporting clauses. No fixture or model prompts."""

import re
from collections import Counter, defaultdict
from math import log, log1p
from urllib.parse import urlsplit

from app.chat.phase7_evaluate import fold
from app.knowledge.document_evidence import EvidencePackage
from app.knowledge.retrieval_catalogue import RankedVersion
from bounded_selection import Bounded, blocked, faithful
from concepts import tokens, understand
from native_view import LATIN, canonical, consistent, native_tag
from passage_choice import allowed, interleave
from scope_selection import DEADLINE, eligible
from selection import provenance, select_passages

# Recognise information types independently of the archive or its answer strings.
FIELDS = [
    (
        r"amount|allowance|stipend|cost|benefit|payable|how much|rupee|rakkam|kitn[ai]|राशि|रक्कम|भत्ता|शुल्क",
        r"₹|\b(?:inr|rs|rupees)\b.{0,15}\d|\d[\d,]*\s*/-",
    ),
    (r"month|mahin|dar[a-z]*mah|मासिक|मही|दरमहा|महिन", r"month|p\.m\.|monthly"),
    (r"percent|marks?|cutoff|टक्क|प्रतिशत", r"\d\s*%|\d+\s*percent"),
    (r"renew|failure|fail|नापास|नूतनीकरण", r"renew|fail|promot|previous year"),
    (
        r"deadline|date|published|period|schedule|window|tarikh|तारीख|कालावधी|तिथि|कब",
        r"\d[./-]\d+[/.-]\d|(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\s*,?\s*\d",
    ),
    (
        r"duration|how long|hours?|minutes?|ghant|kit[iy] vel|कितने घंटे|तास|मिनट",
        r"\b(?:\d+|one|two|three|four|five|six)\s*(?:hr|hours?|min|years?|semesters?)\b",
    ),
    (r"page|index|पान|पृष्ठ", r"page\s*(?:no|number)|\.{3,}\s*\d"),
    (
        r"how many|number of|count|capacity|kitne|kiti|कितन|किती",
        r"\b(?:\d{1,3}|one|two|three|four|five|six|seven|eight|nine|ten|only)\b",
    ),
    (
        r"eligible|eligibility|excluded|applicable|exempt|allowed|patra|पात्र|लागू",
        r"eligib|applicable|excluded|shall|must|only|should|exempt",
    ),
    (r"list|types|groups|kinds|between|प्रकार|सूची|यादी", r"[,;].*(?:[,;]|\band\b|\bor\b)"),
]
FIELDS.extend(
    [
        (
            r"period|interval|window|कालावधी|अवधि",
            r"\d{1,2}[/.-]\d{1,2}[/.-]\d{4}\s*(?:to|[-–])\s*\d{1,2}[/.-]\d{1,2}[/.-]\d{4}",
        ),
        (
            r"how many|types|kinds|users|activities|प्रकार|prakar|उपक्रम",
            r"\w+,\s+[^,.;]{1,55},?\s+(?:and|or)\s+\w+",
        ),
        (
            r"\b(?:which|what|type|government|category|eligibility|renewal|eligible|applicable)\b|पात्र|लाभ",
            r"\b(?:not|only|neither|unless|cannot|must|except)\b",
        ),
        (r"\byear(?:ly)?\b|annual|varshik|वार्षिक", r"per year|annual|per annum"),
        (
            r"(?:renew|fail|नापास|नूतनीकरण)",
            r"(?:not |non[ -]?|ineligible|unsuccessful|fail).{0,40}(?:pay|paid|reimburs|scholarship|allowance)",
        ),
        (r"page|पृष्ठ|पान", r"page\s*(?:no[.]?|number)\s*[:.]\s*\d+"),
    ]
)
FIELDS = [(re.compile(q, re.I), re.compile(a, re.I)) for q, a in FIELDS]
GENERIC = set(
    "mmcoe college student government maha maharashtra mahadbt cet cell page institute department information course admission authority".split()
)
CODES = re.compile(r"(?<!\w)(?:[a-z]\+\+|[a-z]#|[a-z]+[-/][a-z]+|[a-z]+\d+)(?!\w)", re.I)
SOURCE = {"mmcoe": "MMCOE", "mahadbt": "MAHADBT", "nta": "NTA_JEE", "jee": "NTA_JEE"}
SCHEME_SECTIONS = {
    "overview",
    "benefits",
    "eligibility",
    "renewal policy",
    "documents required",
    "department name",
}


def fields(text):
    return {i for i, (_, pattern) in enumerate(FIELDS) if pattern.search(text)}


def named_authority(q):
    explicit = {SOURCE[k] for k in re.findall(r"\b(?:mmcoe|mahadbt|nta|jee)\b", q.lower())}
    if re.search(r"\b(?:state |maha(?:rashtra)? )?cet cell\b", q, re.I):
        explicit.add("MAHA_CET")
    return next(iter(explicit)) if len(explicit) == 1 else None


def year_portal(s, year):
    src = s.source
    url = urlsplit(src.url)
    if src.source != "MAHA_CET" or url.scheme != "https" or url.hostname != "cetcell.mahacet.org":
        return False
    if src.academic_year != year or s.row.academic_year not in (None, year):
        return False
    yr = int(year[:4])
    paths = {f"{yr}-{yr + 1}", f"cap-_{year}", f"cap-{year}", year}
    return yr + 1 == int("20" + year[-2:]) and url.path.lower().strip("/") in paths


def lexical_view(source, english):
    # Even when an inferred topic differs, lexical hints cannot replace the request
    # or set a year, programme, source or other filter.
    if not english or not consistent(source, english):
        return ""

    def literal(t):
        return Counter(s.lower().rstrip(".") for s in LATIN.findall(canonical(t)))

    if literal(source) - literal(english):
        return ""
    first, second = understand(source), understand(english)

    def scope(p):
        explicit = dict(p.profile.explicit)
        if re.search(r"\beconomically weaker sections?\b", p.profile.original, re.I):
            explicit.setdefault("category", "EWS")
            explicit.setdefault("seat", "EWS")
        return explicit

    if first.profile.years != second.profile.years or scope(first) != scope(second):
        return ""
    return english


def content_terms(q):
    text = re.sub(r"(?<=\w)\s*\+\s*\+", "++", canonical(q).lower())
    # Dotted initials and undotted degree abbreviations should have the same key.
    compact = re.sub(r"(?<=[a-z])\.(?=[a-z])", "", text)
    terms = set(tokens(text)) | set(CODES.findall(text))
    if compact != text:
        terms.update(re.findall(r"\b[a-z]{2,6}\b", compact))
    return terms


def unique_order(spans, order):
    """Deduplicate before truncation. A shared parent or high overlap is insufficient."""
    seen = set()
    ranges = defaultdict(list)
    keep = []
    causes = {}
    for i in order:
        span = spans[i]
        scope = provenance(span)
        sig = (scope, fold(span.quote))
        key = (scope, span.row.id)
        if sig in seen:
            causes[i] = "duplicate"
        elif any(a <= span.start and span.end <= b for a, b in ranges[key]):
            causes[i] = "contained"
        else:
            keep.append(i)
            seen.add(sig)
            ranges[key].append((span.start, span.end))
    return keep, causes


class Clauses(Bounded):
    def __init__(self, base, translator):
        super().__init__(base, translator)
        self.labels = [set(t) for t in base.title]

        self.shapes = []
        self.sections = []
        self.normal = []
        self.scope_fields = Counter()
        self.anchors = defaultdict(list)
        self.portals = []
        self.versions = [int(v) for v in base.version]
        self.freq = Counter()
        self.features = []
        self.duplicates = Counter()
        for i, s in enumerate(base.spans):
            src = s.source
            version = self.versions[i]
            heading = (src.section or "").strip().lower()
            text = s.quote.lower()
            features = base.body[i] | set(CODES.findall(text))
            if re.search(r"\b[a-z]\.[a-z]", text):
                features.update(
                    re.findall(r"\b[a-z]{2,6}\b", re.sub(r"(?<=[a-z])\.(?=[a-z])", "", text))
                )
            self.normal.append(" ".join(text.split()))
            self.features.append(features)
            self.freq.update(features)
            self.shapes.append(fields(text))
            self.sections.append(heading)
            self.scope_fields.update(self.shapes[-1])
            self.duplicates[" ".join(text.split())] += 1
            if src.source == "MAHADBT" and heading in SCHEME_SECTIONS:
                self.anchors[version].append(i)
                if heading in ("overview", "department name"):
                    self.labels[version].update(features)
            if (
                src.source == "MAHA_CET"
                and src.academic_year
                and re.fullmatch(r"20\d\d-\d\d", src.academic_year)
                and year_portal(s, src.academic_year)
            ):
                self.portals.append(i)
        df = Counter(t for label in self.labels for t in label)
        self.idf = {t: log((1 + len(self.labels)) / (1 + df[t])) for t in df}
        self.weight = {t: log((1 + len(base.spans)) / (1 + f)) for t, f in self.freq.items()}

    def __call__(self, request):
        return self.search(request, None)

    def search(self, request, record):
        source = request.query
        job = (
            self.workers.submit(self.translator, source)
            if request.mode != "structured" and not request.filters.fact_kind and native_tag(source)
            else None
        )
        pkg, trace, primary = self.base(request)
        en = job.result() if job else ""
        if any(blocked(p.evidence) for p in pkg.results):
            return EvidencePackage("no_match"), {"decision": "withheld"}, []
        decision = trace.get("decision")
        if decision not in ("candidate", "portal_candidate"):
            return pkg, trace, [s for s in primary if not blocked(s)]
        meaning = understand(source)
        profile = meaning.profile
        authority = request.filters.source or named_authority(source)
        years = (request.filters.academic_year,) if request.filters.academic_year else profile.years
        extra = []
        english = lexical_view(source, en)
        if english and faithful(source, english) and decision == "candidate":
            _, other, spans = self.base(request.model_copy(update={"query": english}))
            if other.get("decision") == "candidate":
                extra = spans
        orig = [self.by_id[id(s)] for s in primary]
        alt = [self.by_id[id(s)] for s in extra]
        original = list(interleave(orig, alt))
        requested = canonical(source + " " + english).lower()
        terms = (set(meaning.terms) | content_terms(requested)) - GENERIC
        wants = {i for i, (pattern, _) in enumerate(FIELDS) if pattern.search(requested)}
        base = self.base
        docscores = {}
        for v, label in enumerate(self.labels):
            hits = terms & label
            docscores[v] = sum(self.idf[t] for t in sorted(hits)) / (1 + log1p(len(label)) ** 0.5)
        primary_ids = set(orig)
        siblings = []
        directory = bool(re.search(r"\bportal\b|पोर्टल", requested)) and bool(
            re.search(r"courses?|degree|abhyaskram|पाठ्यक्रम|अभ्यासक्रम|शिक्षा", requested)
        )
        if (
            (decision == "portal_candidate" or directory)
            and len(years) == 1
            and profile.explicit.get("route", "").casefold() in ("", "cap")
            and authority in (None, "MAHA_CET")
        ):
            siblings.extend(i for i in self.portals if year_portal(base.spans[i], years[0]))

        elif (
            decision == "candidate"
            and (authority or meaning.scope) == "MAHADBT"
            and not DEADLINE.search(requested)
        ):
            # A scheme name and the answer are often in different rows. Link only
            # small groups of section siblings in strongly matched source versions.
            for v in sorted(self.anchors, key=lambda v: -docscores[v])[:6]:
                if docscores[v] > 0:
                    siblings.extend(self.anchors[v])
        raw = list(dict.fromkeys(original + siblings))

        def accepts(i):
            s = base.spans[i]
            if authority and s.source.source != authority:
                return False
            if request.filters.topic and not request.filters.source and i not in primary_ids:
                return False
            return (
                i not in self.denied
                and allowed(s, request, profile)
                and (not years or s.source.source != "MMCOE" or eligible(s, years))
            )

        ids = [i for i in raw if accepts(i)]
        if record is not None:
            record.update(original=orig, alternate=alt, siblings=siblings, admitted=ids)
        return self.order(
            ids,
            meaning,
            terms,
            wants,
            docscores,
            record,
            english,
            extra,
            set(siblings) if directory else set(),
        )

    def order(self, ids, meaning, terms, wants, docscores, record, english, extra, directory):
        base = self.base
        # Document evidence and answer-bearing content are different signals.
        # Prefer a dense local clause over words scattered around an entire page.
        weights = {w: min(8, self.weight.get(w, 0)) for w in terms}
        versions = self.versions
        features = {}
        # Inverse frequency of requested fields rewards informative forms (e.g. an
        # interval instead of a lone date), without depending on particular values.
        specificity = {
            f: min(3.0, 0.55 * log1p(len(base.spans) / self.scope_fields[f]))
            if self.scope_fields[f]
            else 0
            for f in wants
        }
        leaders = list(dict.fromkeys(versions[i] for i in ids[:15]))[:4]
        for rank, i in enumerate(ids):
            body = self.features[i]
            v = versions[i]
            hit = body & terms
            matching = sum(weights[t] for t in sorted(hit))
            denominator = 1.0 + 0.32 * log1p(len(body) / 24)
            lexical = matching / denominator
            query_shape = len(wants & self.shapes[i])
            text = base.text[i]
            distinct = self.duplicates[self.normal[i]]
            title = docscores[v]
            # Scheme overview anchors identify the subject even when the amount
            # lives in a different section; repeated site navigation contributes less.
            prior = 1.0 / (1 + rank / 10)
            proximity = 0
            if len(hit) >= 2 and (rank < 40 or matching >= 8):
                spans = re.split(r"[\n;•]|(?<=[!?।])\s+|(?<=[a-z])\.\s+", text)
                proximity = max((sum(t in part for t in sorted(hit)) for part in spans), default=0)
            score = (
                6.0 * prior
                + 0.48 * lexical
                + 1.55 * title
                + 3.2 * query_shape
                + 0.55 * proximity
                - 1.4 * log(distinct)
            )
            if i in directory:
                score += 10
            if v in leaders:
                score += 2.0 / (1 + leaders.index(v))
            shape = self.shapes[i] & wants
            if hit or title > 0:
                score += sum(specificity[f] for f in sorted(shape))
            # A named section in a matching document can complete a question whose
            # subject occurs only in its introduction. Penalize duplicated navigation.
            if v in self.anchors and self.sections[i] in SCHEME_SECTIONS:
                score += min(4, title * 0.8) if shape or hit else 0
            features[i] = (score, rank, len(hit), query_shape, title, distinct)
        best = sorted(ids, key=lambda i: -features[i][0])
        # Keep two strong prior anchors; reserve slots for evidence from
        # independent matching clauses before filling with prior and field relevance.
        # If an answer type is unclear retain the original leading four. Otherwise
        # give competing evidence priority over duplicates with the same subject.
        head = ids[:2] if wants else ids[:4]
        if directory:
            head = list(dict.fromkeys([*best[:2], *ids[:1]]))
        candidates = [i for i in best if i not in head]
        champions = {}
        for i in best:
            if versions[i] in leaders and i not in head:
                champions.setdefault(versions[i], i)
        order = list(
            dict.fromkeys(
                [*head, *candidates[: 5 - len(head)], *champions.values(), *interleave(best, ids)]
            )
        )
        keep, dropped = unique_order(base.spans, order)
        ranked = [base.spans[i] for i in order]
        results = select_passages([base.spans[i] for i in keep[:24]], meaning.profile)
        docs = {}
        for i in dict.fromkeys([*ids[:3], *best[:5], *interleave(best, ids)]):
            s = base.spans[i].source
            if s.version not in docs:
                docs[s.version] = RankedVersion(s.version, s.url, 1 / (1 + len(docs)), 0, 1)
            if len(docs) == 30:
                break
        if any(blocked(p.evidence) for p in results):
            raise ValueError("Restricted evidence")
        if record is not None:
            record.update(ordered=order, unique=keep, dropped=dropped, scores=features)
        return (
            EvidencePackage("available" if results else "no_match", list(docs.values()), results),
            {
                "decision": "clauses",
                "pool": len(ids),
                "translated": bool(extra),
                "lexical": bool(english),
            },
            ranked,
        )

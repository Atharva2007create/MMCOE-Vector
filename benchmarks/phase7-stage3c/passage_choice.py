"""Private reranking of eligible archive windows. No fixtures or answer labels."""

import re
from collections import Counter
from math import log, log1p

from app.knowledge.document_evidence import EvidencePackage
from app.knowledge.retrieval_catalogue import RankedVersion
from concepts import tokens, understand
from native_view import consistent, native_tag
from selection import select_passages
from supplement import permit

PERSON_PREFIX = re.compile(r"\b(?:mr|ms|mrs|dr|prof)\.\s+[A-Z]")
PERSON_LINE = re.compile(r"(?:[A-Z][a-z]+\s+){1,3}[A-Z][a-z]+")


def private_list(text):
    if len(PERSON_PREFIX.findall(text)) >= 2:
        return True
    lines = [s.strip() for s in text.splitlines() if s.strip()]
    return len(lines) >= 4 and sum(bool(PERSON_LINE.fullmatch(s)) for s in lines) >= max(
        4, 0.75 * len(lines)
    )


def allowed(s, request, profile):
    src = s.source
    f = request.filters
    if (
        not src.active
        or f.source
        and src.source != f.source
        or f.version
        and src.version != f.version
    ):
        return False
    if f.examination_year and src.examination_year != f.examination_year:
        return False
    years = (f.academic_year,) if f.academic_year else profile.years
    if years:
        if any(year and year not in years for year in (src.academic_year, s.row.academic_year)):
            return False
        if src.source == "MMCOE" and (
            src.academic_year not in years or s.row.verification != "VERIFIED"
        ):
            return False
    programme = f.programme or profile.explicit.get("programme")
    if programme and s.row.programme and programme != s.row.programme:
        return False
    return s.row.verification != "CONFLICTING"


def compact(text, terms, limit=42):
    """Take the densest continuous word interval. Keep the original span for evidence."""
    words = text.split()
    if len(words) <= limit:
        return text
    hit = [int(bool(terms.intersection(tokens(x)))) for x in words]
    value = best = sum(hit[:limit])
    at = 0
    for end in range(limit, len(words)):
        value += hit[end] - hit[end - limit]
        if value > best:
            at, best = end - limit + 1, value
    return " ".join(words[at : at + limit])


def interleave(*groups):
    seen = set()
    for i in range(max(map(len, groups))):
        for group in groups:
            if i < len(group) and group[i] not in seen:
                seen.add(group[i])
                yield group[i]


class PassageChoice:
    def __init__(self, service, pair, translator=None, budget=16):
        self.base = service
        self.model = pair
        self.translator = translator
        self.budget = budget
        self.by_id = {id(p): i for i, p in enumerate(service.spans)}
        self.denied = {
            i
            for i, s in enumerate(service.spans)
            if private_list(s.quote) or private_list(s.row.content)
        }
        self.headers = [frozenset(tokens(s.source.section or "")) for s in service.spans]
        self.weights = {
            k: log((len(service.spans) + 1) / (len(v) + 1))
            for k, v in service.postings.data.items()
        }

    def shortlist(self, request, meaning, original, extra, english):
        base = self.base
        ordered = {}
        for group in (extra, original):
            for n, s in enumerate(group):
                i = self.by_id[id(s)]
                if i not in ordered or n < ordered[i]:
                    ordered[i] = n
        indices = [
            i
            for i in ordered
            if i not in self.denied and allowed(base.spans[i], request, meaning.profile)
        ]
        indices.sort(key=ordered.get)
        query = english or request.query
        terms = set(tokens(query, True)) | set(meaning.terms)
        # Residual terms specific to the clause have higher inverse frequency inside a
        # particular document. Title matches alone cannot select its supporting span.
        shared = Counter()
        sizes = Counter()
        weights = {t: self.weights.get(t, 0) for t in terms}
        for i in indices:
            v = base.version[i]
            sizes[v] += 1
            shared.update((v, t) for t in base.body[i] & terms)
        focus = {}
        for i in indices:
            v = base.version[i]
            body = base.body[i] & terms
            relevance = sum(
                weights[t] * (1 + log((1 + sizes[v]) / (1 + shared[v, t]))) for t in sorted(body)
            )
            field = sum(
                weights[t] for t in sorted((base.title[v] | self.headers[i]) & terms - body)
            )
            focus[i] = (relevance + field) / (1 + log1p(len(base.body[i])) ** 0.5)
        by_clause = sorted(indices, key=lambda i: -focus[i])
        # Preserve a joint candidate lane and reserve an independent route for exact anchors.
        local = {}
        for i in indices:
            local.setdefault(base.version[i], []).append(i)
        for group in local.values():
            group.sort(key=lambda i: -focus[i])
        # The best clause from a strong version may be hundreds of places down
        # the global list. Reserve competing within-version proposals before truncation.
        leaders = [group[:6] for group in list(local.values())[:5]]
        lifted = list(interleave(*leaders)) if leaders else []
        queue = list(interleave(indices, by_clause, lifted))
        shortlist = []
        fingerprints = set()
        for i in queue:
            s = base.spans[i]
            fp = (s.source.version, s.source.academic_year, s.row.programme, s.quote.casefold())
            if fp in fingerprints:
                continue
            fingerprints.add(fp)
            shortlist.append(i)
            if len(shortlist) == self.budget:
                break
        return indices, queue, shortlist, terms

    def rerank(self, request, meaning, original, extra, english):
        indices, queue, shortlist, terms = self.shortlist(
            request, meaning, original, extra, english
        )
        spans = self.base.spans
        # Context is only used for joint relevance. Never expose a generated quote.
        passages = []
        for i in shortlist:
            s = spans[i]
            header = (s.source.section or s.source.title)[:52]
            passages.append(header + " | " + compact(s.quote, terms))
        q = english or (request.query if meaning.detected.language == "en" else meaning.normalized)
        logits = self.model(q, passages)
        return indices, queue, shortlist, logits

    def package(self, meaning, indices, queue, shortlist, logits, strength=0.3):
        spans = self.base.spans
        prior = {i: n for n, i in enumerate(queue)}
        joint = dict(zip(shortlist, logits, strict=True))

        def score(i):
            return strength * float(joint[i]) - log1p(prior[i])

        ordered = sorted(shortlist, key=lambda i: -score(i))
        # Keep the highest-confidence direct hits. Treat the cross-encoder as
        # a competing view, never a veto over a high-ranked independent anchor.
        alternatives = [i for i in ordered if i not in indices[:3]]
        merged = list(dict.fromkeys([*indices[:3], *alternatives[:2], *queue]))
        # Protect distinct requested clauses against redundant high scorers.
        if len(meaning.parts) > 1:
            picked = []
            for part in meaning.parts:
                if len(set(part)) < 2:
                    continue
                match = next((i for i in merged if set(part) <= self.base.body[i]), None)
                if match is not None:
                    picked.append(match)
            merged = list(dict.fromkeys([*merged[:3], *picked, *merged]))
        ranked = [spans[i] for i in merged]
        docs = {}
        anchors = {}
        for i in indices:
            anchors.setdefault(spans[i].source.version, i)
            if len(anchors) == 4:
                break
        for i in dict.fromkeys([*anchors.values(), *merged]):
            span = spans[i]
            src = span.source
            if src.version not in docs:
                docs[src.version] = RankedVersion(src.version, src.url, 1 / (len(docs) + 1), 0, 1)
            if len(docs) == 30:
                break
        results = select_passages(ranked, meaning.profile)
        if any(not permit(x.evidence) for x in results):
            raise ValueError("Disclosure violation")
        return (
            EvidencePackage("available" if results else "no_match", list(docs.values()), results),
            {"decision": "joint", "pairs": len(shortlist), "pool": len(indices)},
            ranked,
        )

    def __call__(self, request):
        package, trace, pool = self.base(request)
        if trace.get("decision") != "candidate" or not pool:
            if any(self.by_id.get(id(s)) in self.denied for s in pool):
                clean = [s for s in pool if self.by_id.get(id(s)) not in self.denied]
                if any(self.by_id.get(id(x.evidence)) in self.denied for x in package.results):
                    return EvidencePackage("no_match"), {"decision": "withheld"}, []
                return package, trace, clean
            return package, trace, pool
        english = (
            self.translator(request.query) if self.translator and native_tag(request.query) else ""
        )
        extra = []
        if english and consistent(request.query, english):
            _, alternate, other = self.base(request.model_copy(update={"query": english}))
            if alternate.get("decision") == "candidate":
                extra = other
        else:
            english = ""
        meaning = understand(request.query)
        result, info, out = self.package(
            meaning, *self.rerank(request, meaning, pool, extra, english)
        )
        info["translated"] = bool(english)
        return result, info, out

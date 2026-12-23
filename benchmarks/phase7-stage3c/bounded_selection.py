"""Offline-only passage selection. No evaluation metadata, network or response generation."""

import re
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

from app.knowledge.document_evidence import EvidencePackage
from app.knowledge.retrieval_catalogue import RankedVersion
from concepts import understand
from integrated import Integrated, prepare
from native_view import LATIN, canonical, consistent, native_tag
from passage_choice import PassageChoice, allowed, interleave, private_list
from selection import select_passages
from supplement import permit

TITLE = re.compile(
    r"(?<!\w)(?:mr|mrs|ms|prof|dr|shri|smt|kumari|श्री|श्रीमती|डॉ)(?:[.।]|\s+)(?=\s*[^\W\d_])", re.I
)
ENTITY = frozenset(
    "mba mca btech mtech bpharm mhtcet cet jee nta fra aicte mmcoe mahadbt cap quota obc ews tfws nursing dental mechanical electrical pharmacy engineering computer management postgraduate undergraduate syllabus brochure notice deadline scholarship".split()
)


def blocked(span):
    src = span.source
    body = "\n".join((src.title, src.section or "", span.row.content))
    return (
        not src.active
        or not permit(span)
        or private_list(span.row.content)
        or private_list(span.quote)
        or len(TITLE.findall(body)) >= 2
        or len(TITLE.findall(span.quote)) >= 2
    )


def filtered_base(engine, entries, vectors, mask, encoder, clean):
    # Drop restricted parents BEFORE Integrated can make even a transient package.
    # Slice the existing representations only. No re-encoding or persisted index.
    items = []
    offsets = []
    for i, s, context in prepare(entries, mask):
        if not blocked(s):
            items.append((s, context))
            offsets.append(i)
    matrix = vectors[offsets]
    for j, i in enumerate(offsets):
        if i in clean:
            matrix[j] = clean[i]
    return Integrated(engine, items, matrix, range(len(items)), encoder)


def faithful(source, english):
    if not english or not consistent(source, english):
        return False

    def literal(x):
        return Counter(t.casefold().rstrip(".") for t in LATIN.findall(canonical(x)))

    if literal(source) - literal(english):
        return False
    src, alt = understand(source), understand(english)
    if src.profile.years != alt.profile.years or src.profile.explicit != alt.profile.explicit:
        return False
    if src.scope and src.scope != alt.scope:
        return False
    if (set(src.terms) & ENTITY) != (set(alt.terms) & ENTITY):
        return False
    return True


def preserve(anchors, additions, queue, body):
    """Keep direct hits. Defer redundant alternatives without collapsing siblings."""
    order = list(dict.fromkeys(anchors))
    deferred = []
    for i in dict.fromkeys([*additions, *queue]):
        if i in order:
            continue
        a = body[i]
        if a and any(len(a & body[j]) >= 0.85 * len(a | body[j]) for j in order[:24]):
            deferred.append(i)
        else:
            order.append(i)
        if len(order) >= 24:
            break
    return list(dict.fromkeys([*order, *deferred, *queue]))


class Bounded(PassageChoice):
    def __init__(self, base, translator):
        super().__init__(base, None, translator, budget=0)
        if any(blocked(s) for s in base.spans):
            raise ValueError("Unscreened archive")
        self.workers = ThreadPoolExecutor(max_workers=2)

    def close(self):
        self.workers.shutdown()

    def __call__(self, request):
        job = None
        if (
            request.mode != "structured"
            and not request.filters.fact_kind
            and native_tag(request.query)
        ):
            job = self.workers.submit(self.translator, request.query)
        package, trace, pool = self.base(request)
        english = job.result() if job else ""
        if any(blocked(x.evidence) for x in package.results):
            return EvidencePackage("no_match"), {"decision": "withheld"}, []
        if trace.get("decision") != "candidate" or not pool:
            return package, trace, [s for s in pool if not blocked(s)]
        meaning = understand(request.query)
        extra = []
        if faithful(request.query, english):
            _, other, spans = self.base(request.model_copy(update={"query": english}))
            if other.get("decision") == "candidate":
                extra = spans
        if not extra:
            english = ""
        indices, queue, _, _ = self.shortlist(request, meaning, pool, extra, english)
        valid = set(indices)

        def lane(spans):
            return [self.by_id[id(s)] for s in spans if self.by_id[id(s)] in valid]

        direct = lane(pool)
        alternate = lane(extra)
        # A single view must not displace its own best five with weaker proposals.
        # When views agree on a version prefer the original order within that version.
        anchors = direct[:5]
        if alternate and (
            not direct or self.base.version[alternate[0]] != self.base.version[direct[0]]
        ):
            anchors = list(interleave(direct, alternate))[:5]
        proposals = list(interleave(direct, alternate, queue))
        order = preserve(anchors, proposals, queue, self.base.body)
        ranked = [self.base.spans[i] for i in order]
        docs = {}
        for i in dict.fromkeys([*indices, *order]):
            s = self.base.spans[i].source
            docs.setdefault(s.version, RankedVersion(s.version, s.url, 1 / (1 + len(docs)), 0, 1))
            if len(docs) == 30:
                break
        selected = select_passages(ranked, meaning.profile)
        if any(
            blocked(x.evidence) or not allowed(x.evidence, request, meaning.profile)
            for x in selected
        ):
            return EvidencePackage("no_match"), {"decision": "withheld"}, []
        return (
            EvidencePackage("available" if selected else "no_match", list(docs.values()), selected),
            {"decision": "bounded", "translated": bool(extra), "pool": len(order)},
            ranked,
        )

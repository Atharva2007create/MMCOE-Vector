"""Bounded query–passage reranking over the verified archive and cached E5 vectors."""

import re
from collections import Counter
from math import log1p

import numpy as np
from app.knowledge.common import search_form
from app.knowledge.document_evidence_stage3b import LOCATOR
from app.knowledge.retrieval_catalogue import words

DATE_VALUE = re.compile(
    r"\b(?:[0-3]?\d[./-][01]?\d[./-](?:20\d{2}|\d{2})|"
    r"[0-3]?\d(?:st|nd|rd|th)?\s+(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|april|may|june|"
    r"july|aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?))\b"
)
DATE_QUESTION = re.compile(
    r"\b(?:last date|deadline|tarikh|tareekh|kadhi|kaba?)\b|तारीख|दिनांक|कधी|अंतिम मुदत"
)
DEADLINE = re.compile(r"\b(?:extend\w*|revised|last date|deadline|up to)\b|अंतिम|मुदत|अवधी")
DOCUMENT_LOOKUP = re.compile(
    r"\b(?:locate|find|show|identify) (?:the |an? )?(?:official )?(?:document|notice|bulletin|page|link)\b"
)
FIELD = {
    "eligibility": re.compile(
        r"\b(?:eligible|must|shall|compulsory|have passed|required|subject to)\b|पात्र|अनिवार्य|आवश्यक"
    ),
    "exception": re.compile(
        r"\b(?:except|exempt|unless|only if|relaxation|provided that)\b|अपवाद|सूट|शिवाय|केवल"
    ),
    "prohibition": re.compile(
        r"\b(?:prohibited|not allowed|not permitted|may not|permitted)\b|मनाई|पाबंदी|परवानगी"
    ),
    "comparison": re.compile(r"\b(?:whereas|difference|instead|versus|than)\b|तुलना|फरक|अंतर"),
    "amount": re.compile(
        r"(?:₹|rs\.?\s*|inr\s*)\d|\d[\d., ]*\s*(?:%|(?:percent|rupees)\b)|\b(?:tuition fee|development fee)\b"
    ),
    "location": re.compile(r"\b(?:helpdesk|contact|address|located|office)\b|@|पत्ता|संपर्क"),
}


def field_support(meaning, body):
    relations = set(meaning.relationships)
    asked_deadline = DATE_QUESTION.search(search_form(meaning.original))
    if asked_deadline:
        relations.add("date")
    if not relations:
        return 0.0
    signals = [float(bool(FIELD[field].search(body))) for field in relations if field in FIELD]
    if "date" in relations:
        actual_date = bool(DATE_VALUE.search(body))
        signals.append(
            float(actual_date)
            * (0.55 + 0.45 * bool(DEADLINE.search(body)) if asked_deadline else 1)
        )
    return max(signals, default=0.0)


def semantic_scores(candidates, query_vector):
    scores = np.einsum("ij,j->i", candidates, query_vector)
    low, high = np.quantile(scores, [0.1, 0.9])
    return np.clip((scores - low) / max(high - low, 0.015), 0, 1.2)


class PassageReranker:
    """Score a bounded prefix using semantic, lexical, heading and field agreement."""

    def __init__(self, spans, vectors, original, canonical, meaning):
        self.spans = spans
        self.original = semantic_scores(vectors, original)
        self.canonical = semantic_scores(vectors, canonical)
        self.meaning = meaning
        self.bodies = [search_form(span.quote) for span in spans]
        self.body_terms = [set(words(body)) for body in self.bodies]
        self.headings = [
            set(words(" ".join(filter(None, (span.source.title, span.source.section)))))
            for span in spans
        ]
        self.frequency = Counter(term for body in self.body_terms for term in body)
        self.fields = np.fromiter(
            (field_support(meaning, body) for body in self.bodies), dtype=float
        )

    def lexical(self, question):
        terms = {
            term: log1p(len(self.spans) / (1 + self.frequency[term]))
            for term in sorted(set(words(question)))
            if self.frequency[term] or any(term in heading for heading in self.headings)
        }
        total = sum(terms.values()) or 1.0
        body = [
            sum(weight for term, weight in terms.items() if term in row) / total
            for row in self.body_terms
        ]
        heading = [
            sum(weight for term, weight in terms.items() if term in row) / total
            for row in self.headings
        ]
        return np.asarray(body), np.asarray(heading)

    def rank(self, representation):
        original = self.meaning.original
        canonical = self.meaning.canonical
        if representation == "original":
            semantic, (body, heading) = self.original, self.lexical(original)
        elif representation == "normalized":
            semantic, (body, heading) = self.canonical, self.lexical(canonical)
        elif representation == "combined":
            semantic = 0.65 * np.maximum(self.original, self.canonical) + 0.35 * self.original
            body1, heading1 = self.lexical(original)
            body2, heading2 = self.lexical(canonical)
            body = np.maximum(body1, body2)
            heading = np.maximum(heading1, heading2)
        else:
            raise ValueError(f"Unknown query representation {representation}")
        prior = 1.0 / (1 + np.arange(len(self.spans)) / 16)
        # Give field-bearing clauses a lift when the passage still agrees with the query.
        scores = (
            0.44 * semantic
            + 0.22 * body
            + 0.08 * heading
            + 0.14 * prior
            + 0.12 * self.fields * np.maximum(body, semantic)
        )
        order = np.argsort(-scores, kind="stable")
        return [self.spans[i] for i in order]


def document_order(documents, ranked_passages, meaning):
    """Promote documents with strong supporting spans inside the retained shortlist."""
    if not (set(meaning.relationships) - {"location"}) and (
        LOCATOR.search(meaning.canonical) or DOCUMENT_LOOKUP.search(meaning.canonical)
    ):
        return list(documents)
    passage_order = dict.fromkeys(span.source.version for span in ranked_passages)
    ranks = {version: rank for rank, version in enumerate(passage_order, 1)}
    scored = []
    for rank, document in enumerate(documents, 1):
        evidence_rank = ranks.get(document.id)
        relevance = 0.52 / (8 + rank) + (0.48 / (8 + evidence_rank) if evidence_rank else 0)
        scored.append((relevance, rank, document))
    scored.sort(key=lambda item: (-item[0], item[1]))
    return [document for _, _, document in scored]

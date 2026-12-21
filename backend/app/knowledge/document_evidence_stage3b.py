"""Staged documentary evidence retrieval with independent parent and passage ranking."""

import re
from collections import Counter
from math import log1p, sqrt

from sqlalchemy import text

from app.knowledge.disclosure import restricted_passage
from app.knowledge.document_catalog import ranked_passages
from app.knowledge.document_evidence import (
    DOCUMENT_LIMIT,
    PACKAGE_LIMIT,
    PASSAGE_VERSIONS,
    CandidatePassage,
    EvidencePackage,
    applicable_versions,
    retrieve_evidence,
)
from app.knowledge.documentary import Passage, split_passages
from app.knowledge.documentary_query import RELATION_PATTERNS, interpret_documentary_query
from app.knowledge.embeddings import MODEL_ID, vector_literal
from app.knowledge.execution import execute_read
from app.knowledge.regulatory_evidence import regulatory_scope, verified_fee_rows
from app.knowledge.retrieval import (
    CITATION_SELECT,
    COMMON_METADATA,
    DOCUMENT_AUTHORITIES,
    EVIDENCE_JOIN,
    METADATA_WORD,
    TOPIC_FAMILY,
    Citation,
    EvidenceResult,
    KnowledgeService,
    SearchResponse,
    document_keywords,
    query_conditions,
    requires_confirmation,
)
from app.knowledge.retrieval_catalogue import VersionCatalogue, words

PROFILES = (
    "interpretation",
    "passages",
    "combined",
    "combined_dense",
    "hybrid",
    "catalogue_fallback",
)
PROSE = re.compile(r"\S+")
FIELD_SIGNAL = dict(RELATION_PATTERNS)
FIELD_SIGNAL["date"] = re.compile(
    r"\b(?:published|issued|date|on\s+\d{1,2})\b|\b\d{1,2}[./-]\d{1,2}[./-]20\d{2}\b",
    re.I,
)
FIELD_SIGNAL["amount"] = re.compile(r"\b(?:fee|tuition|rupees|percent)\b|\d+(?:\.\d+)?\s*%", re.I)


def parent_rows(connection, versions, lexical, where, params, vector):
    dense = (
        "1-(b.embedding <=> CAST(:vector AS vector))"
        if vector is not None
        else "CAST(NULL AS double precision)"
    )
    embedding_join = (
        "LEFT JOIN kb_embedding b ON b.chunk_id=c.id AND b.model_id=:model"
        if vector is not None
        else ""
    )
    union = " OR (similarity IS NOT NULL AND dense_position<=10)" if vector is not None else ""
    ranked = connection.execute(
        text(f"""WITH lex AS MATERIALIZED (
            SELECT to_tsquery('simple', string_agg(quote_literal(term), ' | ')) AS query
            FROM unnest(tsvector_to_array(to_tsvector('simple', :lexical))) term
        ), scores AS MATERIALIZED (
            SELECT e.id AS evidence_id, v.id AS version,
                ts_rank_cd(c.search_vector, lex.query) +
                    0.30 * ts_rank_cd(to_tsvector('simple', coalesce(e.section,'')), lex.query) AS lexical,
                {dense} AS similarity, e.page, e.row_no
            FROM kb_evidence e JOIN kb_chunk c ON c.id=e.chunk_id {EVIDENCE_JOIN}
            {embedding_join} CROSS JOIN lex
            WHERE v.id=ANY(:versions) AND c.active AND {where}
        ), lanes AS (
            SELECT evidence_id, similarity, row_number() OVER (
                PARTITION BY version ORDER BY lexical DESC NULLS LAST,page NULLS LAST,
                    row_no NULLS LAST,evidence_id
            ) AS lexical_position,
            row_number() OVER (
                PARTITION BY version ORDER BY similarity DESC NULLS LAST,evidence_id
            ) AS dense_position
            FROM scores
        )
        SELECT {CITATION_SELECT}, c.id, c.body, v.document_id,
            lanes.lexical_position, lanes.dense_position, lanes.similarity
        FROM lanes JOIN kb_evidence e ON e.id=lanes.evidence_id
        JOIN kb_chunk c ON c.id=e.chunk_id {EVIDENCE_JOIN}
        WHERE lexical_position<=12{union}
        ORDER BY version, lexical_position, dense_position"""),
        {**params, "versions": versions, "lexical": lexical, "model": MODEL_ID, "vector": vector},
    ).mappings()
    for row in ranked:
        if restricted_passage(row["body"], row["url"]):
            continue
        yield (
            EvidenceResult(
                id=row["id"],
                type="chunk",
                verification=row["review_status"],
                academic_year=row["academic_year"],
                content=row["body"],
                citations=[Citation.model_validate(row)],
                record={"document_id": row["document_id"]},
            ),
            row["lexical_position"],
            row["dense_position"] if row["similarity"] is not None else 0,
        )


def passage_windows(parent):
    leaves = split_passages(parent)
    body = parent.content or ""
    if parent.citations[0].table_no is not None or len(leaves) <= 1:
        return leaves
    if len(body) <= 560:
        return [Passage(parent, 0, len(body))]
    tokens = list(PROSE.finditer(body))
    return [
        Passage(parent, tokens[i].start(), tokens[min(i + 53, len(tokens) - 1)].end())
        for i in range(0, len(tokens), 30)
    ]


def ranked_children(parents, meaning, priors):
    candidates = []
    for row, lexical_position, dense_position in parents:
        citation = row.citations[0]
        head = frozenset(words(citation.section or ""))
        for passage in passage_windows(row):
            if not restricted_passage(passage.quote, citation.url):
                candidates.append(
                    (
                        passage,
                        words(passage.quote),
                        head,
                        lexical_position,
                        dense_position,
                    )
                )
    frequency = Counter(word for _, tokens, _, _, _ in candidates for word in set(tokens))
    weights = {word: log1p(len(candidates) / (1 + frequency[word])) for word in meaning.terms}
    pairs = set(zip(words(meaning.canonical), words(meaning.canonical)[1:]))
    relevance = {}
    for passage, tokens, head, lexical_position, dense_position in candidates:
        source = passage.source
        if meaning.years and source.academic_year and source.academic_year not in meaning.years:
            continue
        coverage = sum(weights[word] for word in meaning.terms.intersection(tokens))
        pair_score = sum(
            min(weights[first], weights[second]) * 0.25
            for first, second in pairs.intersection(zip(tokens, tokens[1:]))
            if first in weights and second in weights
        )
        field = sum(
            bool(FIELD_SIGNAL[name].search(passage.quote.casefold()))
            for name in meaning.relationships
        )
        score = (
            (coverage + pair_score) / sqrt(1 + len(tokens) / 60)
            + 0.25 * len(head & meaning.terms)
            + 0.45 * field
            + 1.15 * priors[source.version]
            + 1.25 / lexical_position
            + (0.7 / dense_position if dense_position else 0)
        )
        status = "conflicting" if passage.row.verification == "CONFLICTING" else "candidate"
        # Retrieval relevance and provenance are retained for the downstream claim verifier.
        applicability = (
            "scope_unresolved"
            if (meaning.years and not source.academic_year) or meaning.explicit.get("programme")
            else "eligible"
        )
        relevance[passage.key] = CandidatePassage(passage, score, applicability, status)
    return sorted(relevance.values(), key=lambda item: (-item.relevance, item.evidence.key))


LOCATOR = re.compile(
    r"official (?:page|link|source)|adhikrut|आधिकारिक|अधिकृत|locate (?:the|an) (?:source|document)"
)


def legacy_catalogue(engine, request, meaning):
    filters = request.filters
    where, params = query_conditions(filters)
    keywords, _ = document_keywords(meaning.canonical, filters.topic)
    sources = DOCUMENT_AUTHORITIES.get(
        filters.topic, ("MMCOE", "MAHA_CET", "MAHADBT", "MAHA_FRA", "NTA_JEE")
    )
    params.update(
        catalog_query=" ".join(sorted(set(METADATA_WORD.findall(keywords)) - COMMON_METADATA)),
        authority=TOPIC_FAMILY.get(filters.topic),
        catalog_sources=list(sources),
        catalog_limit=10,
    )

    def read(connection):
        ids = ranked_passages(connection, params, where, EVIDENCE_JOIN, "c.active")
        if not ids:
            return SearchResponse(availability="no_match")
        rows = connection.execute(
            text(f"""SELECT {CITATION_SELECT}, c.id,c.body,v.document_id
            FROM kb_evidence e JOIN kb_chunk c ON c.id=e.chunk_id {EVIDENCE_JOIN}
            WHERE {where} AND c.active AND c.id=ANY(CAST(:ids AS text[]))
                AND r.source_id=ANY(CAST(:catalog_sources AS text[]))
            ORDER BY array_position(CAST(:ids AS text[]),c.id),v.id,e.page NULLS LAST,e.id"""),
            {**params, "ids": ids},
        ).mappings()
        grouped = {}
        for row in rows:
            if not restricted_passage(row["body"], row["url"]):
                grouped.setdefault(
                    row["id"],
                    EvidenceResult(
                        id=row["id"],
                        type="chunk",
                        verification=row["review_status"],
                        citations=[Citation.model_validate(row)],
                        content=row["body"],
                        record={"document_id": row["document_id"]},
                    ),
                )
        return SearchResponse(
            availability="available" if grouped else "no_match", results=list(grouped.values())
        )

    return execute_read(
        engine,
        "catalogue_fallback_stage3b",
        read,
        SearchResponse(availability="service_unavailable"),
    )


def reuse_legacy_passages(engine, request, package, meaning, encoder, *, catalogue_only):
    # Use this lane for source locators with few passage-specific clues. It
    # keeps the parent-version ranking from the repaired catalogue.
    if (
        not LOCATOR.search(meaning.canonical)
        or regulatory_scope(request, meaning) is not None
        or request.document_kind
        or request.document_department
        or request.filters.latest_available
        or request.filters.include_historical_versions
    ):
        return package
    legacy = (
        legacy_catalogue(engine, request, meaning)
        if catalogue_only
        else KnowledgeService(engine, encoder).search(
            request.model_copy(
                update={
                    "query": meaning.canonical[:320],
                    "limit": 30,
                    "candidates": 50,
                    "document_first": True,
                }
            )
        )
    )
    if legacy.availability == "service_unavailable":
        return EvidencePackage("service_unavailable", package.documents, package.results)
    ordered = []
    for row in legacy.results:
        for citation in row.citations:
            if (
                meaning.years
                and citation.academic_year
                and citation.academic_year not in meaning.years
            ):
                continue
            original = row.content or ""
            if not original or restricted_passage(original, citation.url):
                continue
            scoped = row.model_copy(update={"citations": [citation]})
            # Stage 2 ordered original chunks. Keep their exact text and keys.
            ordered.append(
                CandidatePassage(
                    Passage(scoped, 0, len(original)),
                    1 / (1 + len(ordered)),
                    "eligible",
                    "conflicting" if scoped.verification == "CONFLICTING" else "candidate",
                )
            )
            break
    chosen = {}
    for evidence in [*ordered[:3], *package.results[:2], *ordered[3:10], *package.results[2:]]:
        passage = evidence.evidence
        key = (passage.source.version, passage.row.id)
        chosen.setdefault(key, evidence)
    results = list(chosen.values())[:PACKAGE_LIMIT]
    return EvidencePackage(
        "available" if results else package.availability, package.documents, results
    )


def retrieve_stage3b(engine, request, *, profile="combined", encoder=None, catalogue=None):
    if profile not in PROFILES:
        raise ValueError("Unknown documentary experiment")
    if requires_confirmation(request.query):
        return EvidencePackage("confirmation_required")
    if request.mode == "structured" or (request.mode == "hybrid" and request.filters.fact_kind):
        return EvidencePackage("structured_lookup_required")
    meaning = interpret_documentary_query(request.query)
    if profile == "interpretation":
        return retrieve_evidence(
            engine,
            request.model_copy(update={"query": meaning.canonical[:320]}),
            catalogue=catalogue,
        )
    if profile == "passages":
        meaning = type(meaning)(
            meaning.original,
            request.query,
            frozenset(words(request.query)),
            (),
            meaning.relationships,
            meaning.years,
            meaning.explicit,
            meaning.inferred,
            meaning.negated,
        )
    if profile == "combined_dense" and encoder is None:
        raise ValueError("The bounded dense passage experiment requires the retained encoder")
    vector = (
        vector_literal(encoder.encode([meaning.original], "query")[0])
        if profile == "combined_dense"
        else None
    )

    scope = regulatory_scope(request, meaning)

    def read(connection):
        if scope is not None:
            return verified_fee_rows(connection, scope, request)
        filters = request.filters
        where, params = query_conditions(filters)
        if filters.latest_available:
            where += f""" AND v.academic_year=(SELECT max(v.academic_year)
                FROM kb_evidence e {EVIDENCE_JOIN} WHERE {where} AND e.chunk_id IS NOT NULL)"""
        eligible = applicable_versions(connection, request, where, params)
        if not eligible:
            return EvidencePackage("year_unavailable" if filters.academic_year else "no_match")
        labels = catalogue or VersionCatalogue.load(connection)
        authorities = (
            (filters.source,) if filters.source else DOCUMENT_AUTHORITIES.get(filters.topic, ())
        )
        ranked = labels.rank(
            meaning.canonical,
            limit=DOCUMENT_LIMIT,
            sources=authorities,
            year=filters.academic_year,
            eligible=eligible,
        )
        shortlisted = [doc.id for doc in ranked if doc.passages][:PASSAGE_VERSIONS]
        priors = {version: 1 / (i + 1) for i, version in enumerate(shortlisted)}
        lexical = " ".join(dict.fromkeys(words(meaning.canonical)))[:420]
        parents = [
            row
            for i in range(0, len(shortlisted), 3)
            for row in parent_rows(
                connection, shortlisted[i : i + 3], lexical, where, params, vector
            )
        ]
        passages = ranked_children(parents, meaning, priors)
        if hasattr(connection, "candidate_count"):
            connection.candidate_count = len(passages)
        return EvidencePackage(
            "available" if passages else "no_match", ranked, passages[:PACKAGE_LIMIT]
        )

    package = execute_read(
        engine, "document_evidence_stage3b", read, EvidencePackage("service_unavailable")
    )
    if profile in {"hybrid", "catalogue_fallback"} and package.availability in {
        "available",
        "no_match",
    }:
        return reuse_legacy_passages(
            engine,
            request,
            package,
            meaning,
            encoder,
            catalogue_only=profile == "catalogue_fallback",
        )
    return package

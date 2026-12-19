"""Build a bounded evidence package with original, version-scoped archive passages."""

from dataclasses import dataclass, field

from sqlalchemy import text

from app.chat.language import canonical_query
from app.knowledge.disclosure import restricted_passage
from app.knowledge.document_catalog import DEPARTMENT_PATHS, DOCUMENT_IDENTITIES
from app.knowledge.documentary import Passage, split_passages
from app.knowledge.execution import execute_read
from app.knowledge.retrieval import (
    CITATION_SELECT,
    DOCUMENT_AUTHORITIES,
    EVIDENCE_JOIN,
    Citation,
    EvidenceResult,
    query_conditions,
    requires_confirmation,
)
from app.knowledge.retrieval_catalogue import RankedVersion, VersionCatalogue, words

DOCUMENT_LIMIT = 30
PASSAGE_VERSIONS = 6
PASSAGES_PER_VERSION = 8
PACKAGE_LIMIT = 24


@dataclass(frozen=True)
class CandidatePassage:
    evidence: Passage
    relevance: float
    applicability: str
    evidence_status: str


@dataclass
class EvidencePackage:
    availability: str
    documents: list[RankedVersion] = field(default_factory=list)
    results: list[CandidatePassage] = field(default_factory=list)


def applicable_versions(connection, request, where, params):
    # Filtering precedes scoring so a similar title cannot outrank the explicit scope.
    conditions = [where, "c.active"]
    if request.document_kind in DOCUMENT_IDENTITIES:
        conditions.append(
            "regexp_replace(v.title || ' ' || split_part(r.url,'?',1) || ' ' || "
            "coalesce(e.section,''), '[-_/]+', ' ', 'g') ~* :document_label"
        )
        params["document_label"] = DOCUMENT_IDENTITIES[request.document_kind]
    if request.document_department in DEPARTMENT_PATHS:
        conditions.append("strpos(split_part(r.url,'?',1), :department_path)>0")
        params["department_path"] = f"/departments/{DEPARTMENT_PATHS[request.document_department]}/"
    scope = " AND ".join(conditions)
    return set(
        connection.scalars(
            text(f"""SELECT DISTINCT v.id FROM kb_evidence e
        JOIN kb_chunk c ON c.id=e.chunk_id {EVIDENCE_JOIN} WHERE {scope}"""),
            params,
        )
    )


def version_passages(connection, versions, lexical, where, params):
    ranked = connection.execute(
        text(f"""WITH words AS MATERIALIZED (
            SELECT to_tsquery('simple', string_agg(quote_literal(term), ' | ')) AS query
            FROM unnest(tsvector_to_array(to_tsvector('simple', :lexical))) term
        ), ranked AS (
            SELECT {CITATION_SELECT}, c.id, c.body, v.document_id,
                row_number() OVER (PARTITION BY v.id ORDER BY
                    ts_rank_cd(c.search_vector, words.query) DESC NULLS LAST,
                    ts_rank_cd(to_tsvector('simple', coalesce(e.section,'')), words.query)
                        DESC NULLS LAST, e.page NULLS LAST, e.table_no NULLS LAST, e.row_no NULLS LAST,
                    e.id) AS position
            FROM kb_evidence e JOIN kb_chunk c ON c.id=e.chunk_id {EVIDENCE_JOIN}
            CROSS JOIN words WHERE v.id=ANY(:versions) AND c.active AND {where}
        ) SELECT * FROM ranked WHERE position<=:passage_limit ORDER BY version, position"""),
        {**params, "lexical": lexical, "versions": versions, "passage_limit": PASSAGES_PER_VERSION},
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
            row["position"],
        )


def retrieve_evidence(engine, request, *, catalogue=None, semantic_versions=()):
    """Return source and passage ranking separately from downstream claim verification."""
    if requires_confirmation(request.query):
        return EvidencePackage("confirmation_required")
    if request.mode == "structured" or (
        request.mode == "hybrid" and request.filters.fact_kind is not None
    ):
        return EvidencePackage("structured_lookup_required")

    def read(connection):
        filters = request.filters
        where, params = query_conditions(filters)
        if filters.latest_available:
            where += f""" AND v.academic_year=(SELECT max(v.academic_year)
                FROM kb_evidence e {EVIDENCE_JOIN} WHERE {where} AND e.chunk_id IS NOT NULL)"""
        versions = applicable_versions(connection, request, where, params)
        if not versions:
            return EvidencePackage("year_unavailable" if filters.academic_year else "no_match")
        labels = catalogue or VersionCatalogue.load(connection)
        authorities = (
            (filters.source,) if filters.source else DOCUMENT_AUTHORITIES.get(filters.topic, ())
        )
        ranked = labels.rank(
            request.query,
            limit=DOCUMENT_LIMIT,
            sources=authorities,
            year=filters.academic_year,
            semantic=semantic_versions,
            eligible=versions,
        )
        if not ranked:
            return EvidencePackage("no_match")
        # Keep the shortlist visible when an archived source has no usable text.
        passage_versions = [version for version in ranked if version.passages][:PASSAGE_VERSIONS]
        priors = {version.id: 1 / (rank + 1) for rank, version in enumerate(passage_versions)}
        original = set(words(request.query))
        normalized = words(canonical_query(request.query))
        terms = original | set(normalized)
        lexical = " ".join(dict.fromkeys(normalized or sorted(original)))
        candidates = {}
        for start in range(0, len(passage_versions), 3):
            subset = [version.id for version in passage_versions[start : start + 3]]
            for row, position in version_passages(connection, subset, lexical, where, params):
                citation = row.citations[0]
                heading = set(words(citation.section or ""))
                for passage in split_passages(row):
                    if restricted_passage(passage.quote, citation.url):
                        continue
                    matches = set(words(passage.quote)) & terms
                    if not matches:
                        continue
                    relevance = (
                        sum(1 for match in matches if not match.isdigit())
                        + 0.20 * len(heading & terms)
                        + 0.40 * priors[citation.version]
                        + 0.20 / position
                    )
                    status = "conflicting" if row.verification == "CONFLICTING" else "candidate"
                    candidates[passage.key] = CandidatePassage(
                        passage, relevance, "eligible", status
                    )
        results = sorted(candidates.values(), key=lambda item: (-item.relevance, item.evidence.key))
        if hasattr(connection, "candidate_count"):
            connection.candidate_count = len(results)
        return EvidencePackage(
            "available" if results else "no_match", ranked, results[:PACKAGE_LIMIT]
        )

    return execute_read(engine, "document_evidence", read, EvidencePackage("service_unavailable"))

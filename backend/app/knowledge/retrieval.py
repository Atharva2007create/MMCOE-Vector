"""Internal retrieval with strict metadata scoping and auditable rank fusion."""

import re
from collections import defaultdict
from datetime import date
from decimal import Decimal
from typing import Any, Literal, Protocol
from urllib.parse import unquote, urlsplit

from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import text

from .common import search_form
from .disclosure import restricted_passage
from .execution import ReadConnection, execute_read
from .terminology import aliases_for, requires_confirmation

Mode = Literal["keyword", "semantic", "hybrid", "structured"]
Source = Literal["MMCOE", "MAHA_CET", "NTA_JEE", "MAHADBT", "MAHA_FRA"]
Topic = Literal["institution", "admission", "jee", "scholarship", "regulated_fee"]
Status = Literal[
    "VERIFIED", "PARTIALLY_VERIFIED", "UNVERIFIED", "CONFLICTING", "SUPERSEDED", "NOT_AVAILABLE"
]
FactKind = Literal[
    "approved_fee",
    "hostel_fee",
    "intake",
    "programme_offering",
    "cutoff",
    "vacancy",
    "seat_matrix",
    "placement",
    "admission_schedule",
    "scholarship",
    "eligibility",
    "official_contact",
    "deadline",
]
Availability = Literal[
    "available",
    "no_match",
    "year_unavailable",
    "conflicting",
    "historical",
    "unverified",
    "superseded",
    "service_unavailable",
    "confirmation_required",
]
IDENTIFIER = re.compile(r"(?<!\w)(?:EN6156|0?6156(?:\d{5}[A-Z]?)?)(?!\w)", re.I)
METADATA_WORD = re.compile(r"[^\W_]{3,}")
COMMON_METADATA = {
    "mmcoe",
    "college",
    "university",
    "official",
    "find",
    "page",
    "where",
    "pune",
    "what",
    "the",
    "for",
    "does",
    "year",
    "what",
    "its",
    "which",
    "please",
    "how",
    "show",
    "use",
    "about",
    "from",
    "can",
}
TOPIC_FAMILY = {
    "institution": "MMCOE",
    "admission": "MAHA_CET",
    "jee": "NTA_JEE",
    "scholarship": "MAHADBT",
    "regulated_fee": "MAHA_FRA",
}
DOCUMENT_AUTHORITIES = {
    topic: (family, "MMCOE") if topic in {"admission", "regulated_fee"} else (family,)
    for topic, family in TOPIC_FAMILY.items()
}
KIND_TOPIC = {
    "approved_fee": "regulated_fee",
    "hostel_fee": "institution",
    "intake": "admission",
    "programme_offering": "admission",
    "cutoff": "admission",
    "vacancy": "admission",
    "seat_matrix": "admission",
    "placement": "institution",
    "admission_schedule": "admission",
    "scholarship": "scholarship",
    "eligibility": "admission",
    "official_contact": "institution",
    "deadline": "admission",
}
DOCUMENT_FILTERS = {
    "source": "r.source_id",
    "kind": "d.kind",
    "language": "v.language",
    "examination_year": "v.examination_year",
    "version": "v.id",
}
FACT_FILTERS = (
    "fact_kind",
    "programme",
    "branch",
    "route",
    "round",
    "seat_category",
    "quota",
    "fee_type",
    "scheme",
    "exam",
    "institute_code",
    "choice_code",
    "event_date",
)


# Exact aliases cover common admissions vocabulary and transliteration. Keep native terms too.
class EmbeddingProvider(Protocol):
    def encode(self, values: list[str], prefix: str = "passage") -> list[list[float]]: ...


class SearchFilters(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, hide_input_in_errors=True)

    academic_year: str | None = Field(None, pattern=r"^20[0-9]{2}-[0-9]{2}$")
    latest_available: bool = False
    examination_year: int | None = Field(None, ge=2000, le=2099)
    source: Source | None = None
    kind: Literal["html", "pdf", "xlsx", "xml"] | None = None
    language: str | None = Field(None, min_length=2, max_length=24)
    version: str | None = Field(None, pattern=r"^[0-9a-f]{64}$")
    domain: str | None = Field(None, pattern=r"^KD-(?:0[1-9]|1[0-5])$")
    category: str | None = Field(None, pattern=r"^Q(?:0[1-9]|[1-3][0-9]|4[0-7])$")
    topic: Topic | None = None
    verification: Status | None = None
    include_historical_versions: bool = False
    effective_on: date | None = None
    fact_kind: FactKind | None = None
    programme: str | None = Field(None, max_length=80)
    branch: str | None = Field(None, max_length=160)
    route: str | None = Field(None, max_length=80)
    round: str | None = Field(None, pattern=r"^[1-4]$")
    seat_category: str | None = Field(None, max_length=16)
    quota: str | None = Field(None, max_length=40)
    fee_type: str | None = Field(None, max_length=80)
    scheme: str | None = Field(None, max_length=200)
    exam: str | None = Field(None, max_length=40)
    institute_code: str | None = Field(None, pattern=r"^(?:EN|0)?6156$")
    choice_code: str | None = Field(None, pattern=r"^0?6156[0-9]{5}[A-Z]?$")
    event_date: date | None = None

    @model_validator(mode="after")
    def valid_year(self):
        if self.academic_year:
            start, finish = self.academic_year.split("-")
            if self.latest_available or (int(start) + 1) % 100 != int(finish):
                raise ValueError("specify a consecutive academic year or latest-available evidence")
        if self.include_historical_versions and not self.version:
            raise ValueError("historical versions require an explicit document version")
        return self


class SearchRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, hide_input_in_errors=True)

    query: str = Field("", max_length=320)
    mode: Mode = "hybrid"
    filters: SearchFilters = Field(default_factory=SearchFilters)
    limit: int = Field(5, ge=1, le=30)
    candidates: int = Field(30, ge=1, le=120)
    rerank_metadata: bool = True
    document_first: bool = False
    document_kind: str | None = Field(None, max_length=60)
    document_department: str | None = Field(None, max_length=120)

    @model_validator(mode="after")
    def valid_request(self):
        if self.mode != "structured" and (not self.query or self.candidates < self.limit):
            raise ValueError("document retrieval needs a query and enough candidates")
        if self.mode == "structured" and not any(
            getattr(self.filters, name) is not None for name in FACT_FILTERS
        ):
            raise ValueError("structured lookup requires at least one structured filter")
        return self


class Citation(BaseModel):
    title: str
    source: Source
    url: str
    resolved_url: str
    version: str
    artifact: str
    academic_year: str | None
    examination_year: int | None
    language: str | None
    page: int | None
    section: str | None
    table_no: int | None
    row_no: int | None
    active: bool
    published_on: date | None = None


class EvidenceResult(BaseModel):
    id: str
    type: Literal["chunk", "fact"]
    verification: Status
    citations: list[Citation]
    academic_year: str | None = None
    programme: str | None = None
    route: str | None = None
    content: str | None = None
    record: dict[str, Any] | None = None
    score: float | None = None
    semantic_similarity: float | None = None
    ranks: dict[str, int] = Field(default_factory=dict)


class SearchResponse(BaseModel):
    availability: Availability
    results: list[EvidenceResult] = Field(default_factory=list)
    requested_year: str | None = None
    actual_years: list[str] = Field(default_factory=list)
    reason: str | None = None


CITATION_SELECT = """v.title, r.source_id AS source, r.url, v.final_url AS resolved_url,
    v.id AS version, v.artifact_id AS artifact, v.academic_year, v.examination_year,
    v.language, e.page, e.section, e.table_no, e.row_no, v.active, v.review_status, v.published_on"""
EVIDENCE_JOIN = """JOIN kb_version v ON v.id=e.version_id
    JOIN kb_document d ON d.id=v.document_id JOIN kb_resource r ON r.id=v.resource_id"""


def lexical_query(query):
    cleaned = search_form(query)
    vocabulary = aliases_for(cleaned)
    stop_words = {
        "how",
        "what",
        "the",
        "for",
        "is",
        "me",
        "a",
        "of",
        "please",
        "tell",
        "क्या",
        "काय",
        "आहे",
    }
    words = [
        word
        for word in re.split(r"[\s?(),/]+", cleaned)
        if len(word) > 1 and word not in stop_words
    ]
    return " ".join(dict.fromkeys([*words, *vocabulary])), [
        m.group(0).casefold() for m in IDENTIFIER.finditer(cleaned)
    ]


def document_keywords(query, topic):
    keywords, identifiers = lexical_query(query)
    terms = set(keywords.split())
    if topic == "institution" and "scholarship" in terms and "scholarships" not in terms:
        # The simple PostgreSQL dictionary and the title matcher preserve whole words.
        keywords += " scholarships"
    if topic == "admission" and {"eligibility", "reservation", "rules"} & terms:
        keywords += " brochure rules"
    return keywords, identifiers


KEYWORD_BATCH_SIZE = 1024
# Cover-density ranking scales with both document length and query complexity.
# Bound the work per statement for long document titles, keeping the same
# PostgreSQL ordering (including ties) in the subsequent top-N merge.
LONG_QUERY_BATCH_SIZE = 256
KEYWORD_TERMS = """SELECT plainto_tsquery('simple', :lexical) AS all_words,
                         to_tsquery('simple', string_agg(quote_literal(term), ' | ')) AS any_words
                  FROM unnest(tsvector_to_array(to_tsvector('simple', :lexical))) term"""


def rank_broad_keywords(connection, eligible, active, params):
    # Use GIN for membership and carry only IDs through the eligibility join.
    matches = connection.execute(
        text(f"""WITH terms AS MATERIALIZED ({KEYWORD_TERMS}), all_hits AS MATERIALIZED (
            SELECT c.id FROM kb_chunk c CROSS JOIN terms
            WHERE {active} AND c.search_vector @@ terms.all_words
        ), any_hits AS MATERIALIZED (
            SELECT c.id FROM kb_chunk c CROSS JOIN terms
            WHERE {active} AND c.search_vector @@ terms.any_words
        )
        SELECT hits.id, (all_hits.id IS NOT NULL) AS exact FROM any_hits hits
        JOIN ({eligible}) allowed ON allowed.chunk_id=hits.id
        LEFT JOIN all_hits ON all_hits.id=hits.id"""),
        params,
    )
    exact_ids, other_ids = [], []
    for identifier, exact in matches:
        (exact_ids if exact else other_ids).append(identifier)

    # Every exact match outranks every partial match. Skip partial ranking once
    # exact matches fill the limit. Only the best N from each batch can place in
    # the global best N. PostgreSQL uses the original rank and collation throughout.
    limit = params["candidate"]
    if len(exact_ids) >= limit:
        other_ids = []
    ranked = []
    batch_size = (
        LONG_QUERY_BATCH_SIZE
        if len(set(METADATA_WORD.findall(params["lexical"]))) >= 10
        else KEYWORD_BATCH_SIZE
    )
    for exact, identifiers in ((True, exact_ids), (False, other_ids)):
        for start in range(0, len(identifiers), batch_size):
            rows = connection.execute(
                text(f"""WITH terms AS MATERIALIZED ({KEYWORD_TERMS})
                    SELECT c.id, ts_rank_cd(c.search_vector, terms.any_words) AS rank
                    FROM kb_chunk c CROSS JOIN terms WHERE c.id=ANY(CAST(:ids AS text[]))
                    ORDER BY rank DESC, c.id LIMIT :candidate"""),
                {**params, "ids": identifiers[start : start + batch_size]},
            )
            ranked.extend((identifier, rank, exact) for identifier, rank in rows)
    if not ranked:
        return []
    ids, ranks, exact = zip(*ranked, strict=True)
    return list(
        connection.scalars(
            text("""SELECT id FROM unnest(CAST(:ids AS text[]), CAST(:ranks AS real[]),
                    CAST(:exact AS boolean[])) AS hits(id, rank, exact)
                ORDER BY exact DESC, rank DESC, id LIMIT :candidate"""),
            {"ids": list(ids), "ranks": list(ranks), "exact": list(exact), "candidate": limit},
        )
    )


def fact_condition(field):
    if field == "branch":
        # PDF table cells can retain line breaks within the verified branch label.
        return "trim(regexp_replace(f.branch, '[[:space:]]+', ' ', 'g'))=:branch"
    return f"f.{('kind' if field == 'fact_kind' else field)}=:{field}"


def query_conditions(filters, fact=False):
    params = {}
    checks = ["v.review_status <> 'WITHHELD'"]
    if not filters.include_historical_versions:
        checks.extend(("e.active", "v.active"))
    for field, column in DOCUMENT_FILTERS.items():
        value = getattr(filters, field)
        if value is not None:
            checks.append(f"{column} = :{field}")
            params[field] = value
    year_column = "f.academic_year" if fact else "v.academic_year"
    if filters.academic_year:
        checks.append(f"{year_column} = :year")
        params["year"] = filters.academic_year
    if (
        not fact
        and filters.topic == "admission"
        and (filters.academic_year or filters.latest_available)
    ):
        checks.append(
            "NOT (r.source_id='MAHA_CET' AND v.title ILIKE '%CET exam commencement press release%')"
        )
    if filters.latest_available:
        checks.append(f"{year_column} IS NOT NULL")
    if filters.effective_on:
        checks.append("v.effective_on = :effective_on")
        params["effective_on"] = filters.effective_on
    if filters.verification is not None:
        checks.append(f"{'f.status' if fact else 'v.review_status'} = :verification")
        params["verification"] = filters.verification
    if filters.domain or filters.category:
        category = "AND cc.category_id=:category" if filters.category else ""
        domain = "AND kc.domain_id=:domain" if filters.domain else ""
        checks.append(f"""EXISTS (SELECT 1 FROM kb_chunk_category cc JOIN kb_category kc ON kc.id=cc.category_id
            WHERE cc.chunk_id=e.chunk_id {category} {domain})""")
        if filters.category:
            params["category"] = filters.category
        if filters.domain:
            params["domain"] = filters.domain
    fields = [field for field in FACT_FILTERS if getattr(filters, field) is not None]
    if fact:
        if not filters.include_historical_versions:
            checks.append("f.active")
        if filters.verification is None:
            checks.append("f.status IN ('VERIFIED','CONFLICTING')")
    elif fields:
        # Scope descriptive evidence only when structured metadata actually links to the same official version.
        checks.append(
            "EXISTS (SELECT 1 FROM kb_fact f JOIN kb_evidence fe ON fe.id=f.evidence_id WHERE fe.version_id=v.id AND f.active AND "
            + " AND ".join(fact_condition(field) for field in fields)
            + ")"
        )
    for field in fields:
        if fact:
            checks.append(fact_condition(field))
        value = getattr(filters, field)
        params[field] = " ".join(value.split()) if field == "branch" else value
    return " AND ".join(checks), params


def fuse(rankings, authority, statuses):
    ranks = defaultdict(dict)
    for name, identifiers in rankings.items():
        for index, identifier in enumerate(identifiers, 1):
            ranks[identifier][name] = index
    scores = {
        identifier: sum(
            {"identifier": 1.4, "metadata": 1.25, "catalog": 1.45}.get(method, 1) / (60 + rank)
            for method, rank in methods.items()
        )
        + (0.002 if authority.get(identifier) else 0)
        + (0.001 if statuses.get(identifier) == "VERIFIED" else 0)
        for identifier, methods in ranks.items()
    }
    return [
        (identifier, scores[identifier], ranks[identifier])
        for identifier in sorted(scores, key=lambda key: (-scores[key], key))
    ]


def rerank_evidence(fused, keywords, citations, document_ids, limit, *, query="", topic=None):
    """Compare an optional citation-title bonus and document diversity with plain RRF."""
    query_terms = set(METADATA_WORD.findall(keywords)) - COMMON_METADATA
    years = set(re.findall(r"(?<!\d)20\d{2}(?!\d)", search_form(query)))
    successor = bool(re.search(r"mahadbt\s*2(?:\.0)?", query, re.I))
    literal_terms = set(METADATA_WORD.findall(keywords))
    facility_terms = (
        {"admission", "enquiry", "cell"}
        if {"admission", "enquiry", "cell"} <= literal_terms
        else {"sports", "gym"}
        if {"sports", "gym"} <= literal_terms
        else set()
    )
    boosted = []
    for key, score, ranks in fused:
        labels = " ".join(
            f"{citation.title} {' '.join(unquote(urlsplit(citation.url).path).rstrip('/').split('/')[-2:])}"
            for citation in citations[key]
        )
        normalised_labels = search_form(labels).replace("e-tc", "electronics telecommunication")
        matched = query_terms & set(METADATA_WORD.findall(normalised_labels))
        heading_hits = query_terms & set(
            METADATA_WORD.findall(
                search_form(" ".join(getattr(c, "section", None) or "" for c in citations[key]))
            )
        )
        generic = all(not unquote(urlsplit(c.url).path).strip("/") for c in citations[key])
        adjusted = score + 0.004 * min(4, len(matched)) + 0.002 * min(3, len(heading_hits))
        if (
            topic == "institution"
            and facility_terms
            and facility_terms <= set(METADATA_WORD.findall(normalised_labels))
        ):
            adjusted += 0.028
        if years & set(re.findall(r"(?<!\d)20\d{2}(?!\d)", normalised_labels)):
            adjusted += 0.008
        if successor and any(
            urlsplit(c.url).hostname == "mahadbt2.maharashtra.gov.in" for c in citations[key]
        ):
            adjusted += 0.035
        if (
            topic == "admission"
            and "brochure" in query_terms
            and "brochure" in normalised_labels
            and "admission" in normalised_labels
        ):
            adjusted += 0.018
        boosted.append((key, adjusted - (0.006 if generic and query_terms else 0), ranks))
    ordered = sorted(boosted, key=lambda row: (-row[1], row[0]))
    selected, deferred = [], []
    counts = defaultdict(int)
    for item in ordered:
        document = document_ids[item[0]]
        if counts[document] < 1:
            selected.append(item)
            counts[document] += 1
        else:
            deferred.append(item)
    return [*selected, *deferred][:limit]


class KnowledgeService:
    def __init__(self, engine, encoder: EmbeddingProvider | None = None):
        self.engine = engine
        self.encoder = encoder

    def passages_in_versions(self, versions, filters: SearchFilters, query=""):
        """Read a bounded set of original passages from already shortlisted versions."""
        versions = tuple(dict.fromkeys(versions))[:3]
        if not versions:
            return SearchResponse(availability="no_match")
        where, params = query_conditions(filters)

        def read(connection):
            rows = connection.execute(
                text(f"""WITH terms AS MATERIALIZED (
                        SELECT to_tsquery('simple', string_agg(quote_literal(term), ' | ')) AS query
                        FROM unnest(tsvector_to_array(to_tsvector('simple', :query))) term
                    ), scoped AS (
                        SELECT {CITATION_SELECT}, c.id, c.body,
                            row_number() OVER (PARTITION BY v.id
                                ORDER BY ts_rank_cd(to_tsvector('simple', c.body), terms.query)
                                         DESC NULLS LAST, e.page NULLS LAST, e.table_no NULLS LAST,
                                         e.row_no NULLS LAST, e.id) AS position
                        FROM kb_evidence e JOIN kb_chunk c ON c.id=e.chunk_id {EVIDENCE_JOIN}
                        CROSS JOIN terms
                        WHERE {where} AND c.active AND v.id=ANY(:versions)
                    ) SELECT * FROM scoped WHERE position<=64 ORDER BY position, version"""),
                {**params, "versions": list(versions), "query": query[:320]},
            ).mappings()
            items = [
                EvidenceResult(
                    id=row["id"],
                    type="chunk",
                    verification=row["review_status"],
                    academic_year=row["academic_year"],
                    content=row["body"],
                    citations=[Citation.model_validate(row)],
                )
                for row in rows
                if not restricted_passage(row["body"], row["url"])
            ]
            return SearchResponse(availability="available" if items else "no_match", results=items)

        return execute_read(
            self.engine, "pinned_passages", read, SearchResponse(availability="service_unavailable")
        )

    def search(self, request: SearchRequest) -> SearchResponse:
        filters = request.filters
        exact = (
            request.mode == "structured"
            or filters.fact_kind is not None
            and request.mode == "hybrid"
        )
        if not exact and requires_confirmation(request.query):
            return SearchResponse(
                availability="confirmation_required",
                reason="The archive has no live inventory or booking service and cannot establish a personal commitment or an unverified standalone charge.",
            )

        def read(connection):
            results = (
                self.structured(connection, request)
                if exact
                else self.documents(connection, request)
            )
            return self.search_response(results, filters)

        return execute_read(
            self.engine,
            "structured" if exact else request.mode,
            read,
            SearchResponse(
                availability="service_unavailable", requested_year=filters.academic_year
            ),
        )

    @staticmethod
    def search_response(results, filters):
        years = sorted({row.academic_year for row in results if row.academic_year})
        if not results:
            availability = "year_unavailable" if filters.academic_year else "no_match"
        elif any(row.verification == "CONFLICTING" for row in results):
            availability = "conflicting"
        elif all(not citation.active for row in results for citation in row.citations):
            availability = "superseded"
        elif all(row.verification in {"UNVERIFIED", "PARTIALLY_VERIFIED"} for row in results):
            availability = "unverified"
        elif years and all(
            int(year[:4]) < (date.today().year - int(date.today().month < 7)) for year in years
        ):
            availability = "historical"
        else:
            availability = "available"
        return SearchResponse(
            availability=availability,
            results=results,
            requested_year=filters.academic_year,
            actual_years=years,
        )

    def structured(self, connection, request):
        filters = request.filters
        where, params = query_conditions(filters, fact=True)
        params["limit"] = request.limit
        authority = TOPIC_FAMILY.get(filters.topic or KIND_TOPIC.get(filters.fact_kind))
        params["authority"] = authority
        latest = (
            f"AND f.academic_year=(SELECT max(f.academic_year) FROM kb_fact f JOIN kb_evidence e ON e.id=f.evidence_id {EVIDENCE_JOIN} WHERE {where})"
            if filters.latest_available
            else ""
        )
        rows = connection.execute(
            text(f"""SELECT {CITATION_SELECT}, f.id, f.kind AS fact_kind,
            f.academic_year AS fact_year, f.programme, f.branch, f.route, f.round, f.seat_category,
            f.quota, f.fee_type, f.scheme, f.exam, f.institute_code, f.choice_code, f.amount,
            f.unit, f.event_date, f.status, f.details
            FROM kb_fact f JOIN kb_evidence e ON e.id=f.evidence_id {EVIDENCE_JOIN}
            WHERE {where} {latest}
            ORDER BY (r.source_id=CAST(:authority AS text)) DESC NULLS LAST,
                f.academic_year DESC NULLS LAST, f.logical_id, f.id LIMIT :limit"""),
            params,
        ).mappings()
        return [
            EvidenceResult(
                id=row["id"],
                type="fact",
                verification=row["status"],
                citations=[Citation.model_validate(dict(row))],
                academic_year=row["fact_year"],
                programme=row["programme"],
                route=row["route"],
                record={
                    key: str(row[key]) if isinstance(row[key], Decimal) else row[key]
                    for key in (*FACT_FILTERS, "amount", "unit", "details")
                },
            )
            for row in rows
        ]

    def documents(self, connection, request):
        from .document_catalog import (
            DEPARTMENT_PATHS,
            DOCUMENT_IDENTITIES,
            ranked_passages,
            title_year_pattern,
        )
        from .embeddings import MODEL_ID, LocalEncoder, vector_literal

        filters = request.filters
        where, params = query_conditions(filters)
        if pattern := DOCUMENT_IDENTITIES.get(request.document_kind):
            where += (
                " AND regexp_replace(v.title || ' ' || split_part(r.url,'?',1) || ' ' || "
                "coalesce(e.section,''), '[-_/]+', ' ', 'g') ~* :document_label"
            )
            params["document_label"] = pattern
            if department := DEPARTMENT_PATHS.get(request.document_department):
                where += " AND strpos(split_part(r.url,'?',1), :department_path) > 0"
                params["department_path"] = f"/departments/{department}/"
        catalog_sources = DOCUMENT_AUTHORITIES.get(filters.topic)
        catalog = (
            request.document_first
            and request.mode == "hybrid"
            and catalog_sources
            and not (filters.latest_available or filters.include_historical_versions)
        )
        if catalog and filters.academic_year:
            params["title_year"] = title_year_pattern(filters.academic_year)
            # A document with a missing date may supply it explicitly in its title or
            # filename. Conflicting registered dates remain excluded.
            where = where.replace(
                "v.academic_year = :year",
                "(v.academic_year = :year OR (v.academic_year IS NULL "
                "AND (v.title ~ :title_year OR split_part(r.url,'?',1) ~ :title_year)))",
            )
        broad_scope = not params and not filters.latest_available
        params["candidate"] = request.candidates
        keywords, identifiers = document_keywords(request.query, filters.topic)
        params.update(lexical=keywords, identifiers=identifiers)
        eligible = f"SELECT DISTINCT e.chunk_id FROM kb_evidence e {EVIDENCE_JOIN} WHERE {where}"
        if filters.latest_available:
            eligible += f" AND v.academic_year=(SELECT max(v.academic_year) FROM kb_evidence e {EVIDENCE_JOIN} WHERE {where} AND e.chunk_id IS NOT NULL)"
        chunk_join = f"JOIN ({eligible}) allowed ON allowed.chunk_id=c.id"
        active = "c.active" if not filters.include_historical_versions else "TRUE"
        ranked = {}
        similarities = {}
        if request.mode in {"keyword", "hybrid"} and keywords:
            if broad_scope:
                ranked["keyword"] = rank_broad_keywords(connection, eligible, active, params)
            else:
                keyword_sql = f"""SELECT c.id FROM kb_chunk c {chunk_join},
                    plainto_tsquery('simple', :lexical) AS all_words,
                    (SELECT to_tsquery('simple', string_agg(quote_literal(term), ' | ')) AS tokens
                     FROM unnest(tsvector_to_array(to_tsvector('simple', :lexical))) term) AS any_words
                    WHERE {active} AND c.search_vector @@ any_words.tokens
                    ORDER BY (c.search_vector @@ all_words) DESC, ts_rank_cd(c.search_vector, any_words.tokens) DESC, c.id LIMIT :candidate"""
                if filters.topic == "regulated_fee":
                    # Retain the measured, index-driven search for scoped fee notices.
                    keyword_sql = f"""WITH search_terms AS MATERIALIZED (
                        SELECT plainto_tsquery('simple', :lexical) AS all_words,
                               to_tsquery('simple', string_agg(quote_literal(term), ' | ')) AS any_words
                        FROM unnest(tsvector_to_array(to_tsvector('simple', :lexical))) term
                    )
                    SELECT c.id FROM kb_chunk c {chunk_join} CROSS JOIN search_terms
                    WHERE {active} AND c.search_vector @@ search_terms.any_words
                    ORDER BY (c.search_vector @@ search_terms.all_words) DESC,
                             ts_rank_cd(c.search_vector, search_terms.any_words) DESC,
                             c.id LIMIT :candidate"""
                ranked["keyword"] = list(connection.scalars(text(keyword_sql), params))
        if request.mode in {"keyword", "hybrid"} and identifiers:
            ranked["identifier"] = list(
                connection.scalars(
                    text(f"""SELECT c.id FROM kb_chunk c {chunk_join}
                WHERE {active} AND EXISTS (SELECT 1 FROM unnest(CAST(:identifiers AS text[])) term
                    WHERE term=ANY(tsvector_to_array(c.search_vector))) ORDER BY c.id LIMIT :candidate"""),
                    params,
                )
            )
        if catalog:
            params.update(
                authority=TOPIC_FAMILY.get(filters.topic),
                catalog_sources=list(catalog_sources),
                catalog_query=" ".join(
                    sorted(set(METADATA_WORD.findall(keywords)) - COMMON_METADATA)
                ),
                catalog_limit=min(request.candidates, max(10, request.limit)),
            )
            ranked["catalog"] = ranked_passages(connection, params, where, EVIDENCE_JOIN, active)
        elif request.mode == "hybrid" and request.rerank_metadata:
            where_metadata = where
            if filters.latest_available:
                where_metadata += f" AND v.academic_year=(SELECT max(v.academic_year) FROM kb_evidence e {EVIDENCE_JOIN} WHERE {where} AND e.chunk_id IS NOT NULL)"
            params["metadata_terms"] = sorted(
                set(METADATA_WORD.findall(keywords)) - COMMON_METADATA
            )
            params["authority"] = TOPIC_FAMILY.get(filters.topic)
            if params["metadata_terms"]:
                ranked["metadata"] = list(
                    connection.scalars(
                        text(f"""WITH labels AS MATERIALIZED (
                    SELECT v.id, lower(v.title) AS title,
                      replace(lower(regexp_replace(split_part(r.url,'?',1), '^https?://[^/]+', '')), 'e-tc', 'electronics telecommunication') AS path
                    FROM kb_version v JOIN kb_resource r ON r.id=v.resource_id
                ), terms AS MATERIALIZED (
                    SELECT term, '(^|[^[:alnum:]])' || term || '([^[:alnum:]]|$)' AS pattern
                        FROM unnest(CAST(:metadata_terms AS text[])) term
                ), token_matches AS (
                    SELECT hits.id, terms.term, hits.title_match::int, hits.path_match::int
                    FROM terms CROSS JOIN LATERAL (
                        SELECT l.id, l.title ~ terms.pattern AS title_match, l.path ~ terms.pattern AS path_match
                        FROM labels l OFFSET 0
                    ) hits
                    WHERE hits.title_match OR hits.path_match
                ), weighted AS (
                    SELECT id, (2 * title_match + 2 * path_match) * ln(1.0 + 100.0 / count(*) OVER (PARTITION BY term)) AS weight
                    FROM token_matches
                ), matched AS (
                    SELECT id, sum(weight) AS score FROM weighted GROUP BY id
                ), scoped AS MATERIALIZED (
                    SELECT v.document_id, c.id, e.page, e.row_no, e.section,
                        m.score * CASE WHEN r.source_id=CAST(:authority AS text) THEN 1.24 ELSE 1 END AS title_score
                    FROM matched m JOIN kb_evidence e ON e.version_id=m.id
                    JOIN kb_chunk c ON c.id=e.chunk_id {EVIDENCE_JOIN}
                    WHERE {where_metadata} AND {active}
                ), top_documents AS (
                    SELECT document_id, max(title_score) AS title_score FROM scoped
                    GROUP BY document_id ORDER BY title_score DESC, document_id LIMIT :candidate
                ), chosen AS (
                    SELECT DISTINCT ON (t.document_id) c.id, t.document_id, t.title_score
                    FROM top_documents t JOIN scoped e USING (document_id, title_score)
                    JOIN kb_chunk c ON c.id=e.id
                    ORDER BY t.document_id,
                      ts_rank_cd(c.search_vector || setweight(to_tsvector('simple', coalesce(e.section,'')), 'A'),
                        websearch_to_tsquery('simple', array_to_string(CAST(:metadata_terms AS text[]), ' OR '))) DESC,
                      e.page NULLS FIRST, e.row_no NULLS FIRST, c.id
                ) SELECT id FROM chosen ORDER BY title_score DESC, document_id LIMIT :candidate"""),
                        params,
                    )
                )
        if request.mode in {"semantic", "hybrid"}:
            if self.encoder is None:
                self.encoder = LocalEncoder()
            params.update(
                model=MODEL_ID,
                embedding=vector_literal(self.encoder.encode([request.query], "query")[0]),
            )
            rows = connection.execute(
                text(f"""SELECT c.id, 1-(b.embedding <=> CAST(:embedding AS vector)) AS similarity
                FROM kb_embedding b JOIN kb_chunk c ON c.id=b.chunk_id {chunk_join}
                WHERE b.model_id=:model AND {active}
                ORDER BY b.embedding <=> CAST(:embedding AS vector), c.id LIMIT :candidate"""),
                params,
            )
            similarities = {key: score for key, score in rows if score >= 0.80}
            ranked["semantic"] = list(similarities)
        ids = sorted({identifier for identifiers in ranked.values() for identifier in identifiers})
        if isinstance(connection, ReadConnection):
            connection.candidate_count = len(ids)
        if not ids:
            return []
        params["ids"] = ids
        rows = connection.execute(
            text(f"""SELECT {CITATION_SELECT}, c.id, c.body, c.document_id
            FROM kb_evidence e JOIN kb_chunk c ON c.id=e.chunk_id {EVIDENCE_JOIN}
            WHERE {where} AND c.id=ANY(CAST(:ids AS text[])) ORDER BY v.id, e.page NULLS LAST, e.id"""),
            params,
        ).mappings()
        citations = defaultdict(list)
        bodies, statuses, authority, document_ids = {}, {}, {}, {}
        family = TOPIC_FAMILY.get(filters.topic)
        for row in rows:
            if restricted_passage(row["body"], row["url"]):
                continue
            key = row["id"]
            citations[key].append(Citation.model_validate(dict(row)))
            bodies[key] = row["body"]
            document_ids[key] = row["document_id"]
            statuses[key] = row["review_status"] if statuses.get(key) != "VERIFIED" else "VERIFIED"
            authority[key] = authority.get(key, False) or family == row["source"]
        fused = [item for item in fuse(ranked, authority, statuses) if item[0] in citations]
        if request.mode == "hybrid" and request.rerank_metadata:
            fused = rerank_evidence(
                fused,
                keywords,
                citations,
                document_ids,
                request.limit,
                query=request.query,
                topic=filters.topic,
            )
        return [
            EvidenceResult(
                id=key,
                type="chunk",
                content=bodies[key],
                verification=statuses[key],
                citations=citations[key],
                academic_year=(
                    citations[key][0].academic_year or filters.academic_year
                    if catalog
                    else citations[key][0].academic_year
                ),
                score=score,
                semantic_similarity=similarities.get(key),
                ranks=ranks,
            )
            for key, score, ranks in fused[: request.limit]
        ]

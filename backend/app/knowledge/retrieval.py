"""Internal retrieval with strict metadata scoping and auditable rank fusion."""

import re
from collections import defaultdict
from datetime import date
from decimal import Decimal
from typing import Any, Literal, Protocol

from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from .common import search_form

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
]
IDENTIFIER = re.compile(r"(?<!\w)(?:EN6156|0?6156(?:\d{5}[A-Z]?)?)(?!\w)", re.I)
TOPIC_FAMILY = {
    "institution": "MMCOE",
    "admission": "MAHA_CET",
    "jee": "NTA_JEE",
    "scholarship": "MAHADBT",
    "regulated_fee": "MAHA_FRA",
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
ALIASES = (
    (r"(?:शिष्यवृत्ती|छात्रवृत्ति|scholarship|shishyavrutti)", "scholarship"),
    (r"(?:प्रवेश|दाखिला|admission|pravesh|dakhla)", "admission"),
    (r"(?:वसतिगृह|छात्रावास|hostel|vasatigruh)", "hostel"),
    (r"(?:पात्रता|eligibility|patrata)", "eligibility"),
    (r"(?:शुल्क|फीस|fees?|shulka)", "fee"),
    (r"(?:कटऑफ|cut.?off|cutoff)", "cutoff"),
    (r"(?:आरक्षण|reservation|arakshan)", "reservation"),
    (r"(?:कागदपत्र|दस्तावेज|documents?|kagadpatra)", "documents"),
    (r"(?:प्लेसमेंट|placement|नियुक्ति)", "placement"),
)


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


CITATION_SELECT = """v.title, r.source_id AS source, r.url, v.final_url AS resolved_url,
    v.id AS version, v.artifact_id AS artifact, v.academic_year, v.examination_year,
    v.language, e.page, e.section, e.table_no, e.row_no, v.active, v.review_status"""
EVIDENCE_JOIN = """JOIN kb_version v ON v.id=e.version_id
    JOIN kb_document d ON d.id=v.document_id JOIN kb_resource r ON r.id=v.resource_id"""


def lexical_query(query):
    cleaned = search_form(query)
    vocabulary = [term for pattern, term in ALIASES if re.search(pattern, cleaned)]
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
            + " AND ".join(
                f"f.{(field if field != 'fact_kind' else 'kind')}=:{field}" for field in fields
            )
            + ")"
        )
    for field in fields:
        if fact:
            checks.append(f"f.{(field if field != 'fact_kind' else 'kind')}=:{field}")
        params[field] = getattr(filters, field)
    return " AND ".join(checks), params


def fuse(rankings, authority, statuses):
    ranks = defaultdict(dict)
    for name, identifiers in rankings.items():
        for index, identifier in enumerate(identifiers, 1):
            ranks[identifier][name] = index
    scores = {
        identifier: sum(
            (1.25 if method == "identifier" else 1) / (60 + rank)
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


class KnowledgeService:
    def __init__(self, engine, encoder: EmbeddingProvider | None = None):
        self.engine = engine
        self.encoder = encoder

    def search(self, request: SearchRequest) -> SearchResponse:
        filters = request.filters
        try:
            with self.engine.connect() as connection:
                results = (
                    self.structured(connection, request)
                    if request.mode == "structured"
                    else self.documents(connection, request)
                )
                if request.mode == "hybrid" and filters.fact_kind:
                    exact = self.structured(connection, request)
                    results = [*exact, *results][: request.limit]
        except (SQLAlchemyError, OSError, ValueError, ImportError, RuntimeError):
            return SearchResponse(
                availability="service_unavailable", requested_year=filters.academic_year
            )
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
        from .embeddings import MODEL_ID, LocalEncoder, vector_literal

        filters = request.filters
        where, params = query_conditions(filters)
        params["candidate"] = request.candidates
        keywords, identifiers = lexical_query(request.query)
        params.update(lexical=keywords, identifiers=identifiers)
        eligible = f"SELECT DISTINCT e.chunk_id FROM kb_evidence e {EVIDENCE_JOIN} WHERE {where}"
        if filters.latest_available:
            eligible += f" AND v.academic_year=(SELECT max(v.academic_year) FROM kb_evidence e {EVIDENCE_JOIN} WHERE {where} AND e.chunk_id IS NOT NULL)"
        chunk_join = f"JOIN ({eligible}) allowed ON allowed.chunk_id=c.id"
        active = "c.active" if not filters.include_historical_versions else "TRUE"
        ranked = {}
        similarities = {}
        if request.mode in {"keyword", "hybrid"} and keywords:
            ranked["keyword"] = list(
                connection.scalars(
                    text(f"""SELECT c.id FROM kb_chunk c {chunk_join},
                plainto_tsquery('simple', :lexical) AS all_words,
                (SELECT to_tsquery('simple', string_agg(quote_literal(term), ' | ')) AS tokens
                 FROM unnest(tsvector_to_array(to_tsvector('simple', :lexical))) term) AS any_words
                WHERE {active} AND c.search_vector @@ any_words.tokens
                ORDER BY (c.search_vector @@ all_words) DESC, ts_rank_cd(c.search_vector, any_words.tokens) DESC, c.id LIMIT :candidate"""),
                    params,
                )
            )
        if request.mode in {"keyword", "hybrid"} and identifiers:
            ranked["identifier"] = list(
                connection.scalars(
                    text(f"""SELECT c.id FROM kb_chunk c {chunk_join}
                WHERE {active} AND EXISTS (SELECT 1 FROM unnest(CAST(:identifiers AS text[])) term
                    WHERE term=ANY(tsvector_to_array(c.search_vector))) ORDER BY c.id LIMIT :candidate"""),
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
        if not ids:
            return []
        params["ids"] = ids
        rows = connection.execute(
            text(f"""SELECT {CITATION_SELECT}, c.id, c.body
            FROM kb_evidence e JOIN kb_chunk c ON c.id=e.chunk_id {EVIDENCE_JOIN}
            WHERE {where} AND c.id=ANY(CAST(:ids AS text[])) ORDER BY v.id, e.page NULLS LAST, e.id"""),
            params,
        ).mappings()
        citations = defaultdict(list)
        bodies, statuses, authority = {}, {}, {}
        family = TOPIC_FAMILY.get(filters.topic)
        for row in rows:
            key = row["id"]
            citations[key].append(Citation.model_validate(dict(row)))
            bodies[key] = row["body"]
            statuses[key] = row["review_status"] if statuses.get(key) != "VERIFIED" else "VERIFIED"
            authority[key] = authority.get(key, False) or family == row["source"]
        return [
            EvidenceResult(
                id=key,
                type="chunk",
                content=bodies[key],
                verification=statuses[key],
                citations=citations[key],
                academic_year=citations[key][0].academic_year,
                score=score,
                semantic_similarity=similarities.get(key),
                ranks=ranks,
            )
            for key, score, ranks in fuse(ranked, authority, statuses)[: request.limit]
            if key in citations
        ]

from datetime import date, datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from .language import InputScript, Language, LanguageMode, OutputScript

Status = Literal[
    "answered",
    "partially_answered",
    "clarification_required",
    "information_unavailable",
    "conflicting_evidence",
    "out_of_scope",
    "service_unavailable",
]


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)


class Message(Contract):
    message: str = Field(min_length=1, max_length=1500, pattern=r"\S", repr=False)
    language: Literal["en", "hi", "mr"] | None = None
    response_language: LanguageMode | None = None
    response_script: OutputScript | None = None
    request_id: UUID | None = None


class LanguagePreference(Contract):
    language: LanguageMode = "auto"
    script: OutputScript | None = None


class Parameters(Contract):
    year: str | None = None
    exam_year: int | None = None
    programme: str | None = None
    branches: tuple[str, ...] = ()
    route: str | None = None
    round: str | None = None
    exam: str | None = None
    category: str | None = None
    seat: str | None = None
    quota: str | None = None
    choice: str | None = None
    institute: str | None = None
    merit: Decimal | None = None
    measure: Literal["rank", "percentile", "percentage", "marks"] | None = None
    income: Decimal | None = None
    budget: Decimal | None = None
    domicile: str | None = None
    qualification: str | None = None
    candidature: str | None = None
    scheme: str | None = None
    hostel: bool = False


RequestedField = Literal[
    "closing_percentile",
    "closing_percentage",
    "closing_rank",
    "cutoff",
    "intake",
    "seat_matrix",
    "vacancy",
    "tuition",
    "development",
    "approved_total",
    "refundable_deposit",
    "fee_and_mess",
    "hostel_total",
    "placements",
]


class Context(Contract):
    intents: tuple[str, ...] = ()
    requested_field: RequestedField | None = None
    pending_parameters: tuple[str, ...] = ()
    parameters: Parameters = Field(default_factory=Parameters)
    language_preference: LanguageMode = "auto"
    script_preference: OutputScript | None = None
    established_language: Language | None = None
    last_detected_language: Language | None = None
    last_language_script: InputScript | None = None


class Citation(Contract):
    id: str
    evidence_id: str
    source_family: str
    title: str
    url: str
    academic_year: str | None = None
    section: str | None = None
    page: int | None = None
    record_id: str | None = None
    published_on: date | None = None


class Block(Contract):
    kind: str
    text: str
    citations: list[str] = Field(default_factory=list)
    values: dict[str, str] = Field(default_factory=dict)
    original_text: str | None = None
    uses_original_language: bool = False


class Answer(Contract):
    conversation_id: UUID
    message_id: UUID
    timestamp: datetime
    status: Status
    answer: str
    intents: list[str]
    domains: list[str]
    answer_language: Language = "en"
    input_language: str
    input_script: InputScript | None = None
    input_form: str | None = None
    requested_language: LanguageMode | None = None
    answer_script: OutputScript = "native"
    localisation_status: Literal["complete", "contains_original"] = "complete"
    conversation_language: LanguageMode = "auto"
    academic_year: str | None = None
    citations: list[Citation] = Field(default_factory=list)
    blocks: list[Block] = Field(default_factory=list)
    clarification: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    follow_up: list[str] = Field(default_factory=list)
    provider_status: str = "deterministic"


class Session(Contract):
    conversation_id: UUID
    token: str = Field(repr=False)
    expires_at: datetime


class StatusResponse(Contract):
    available: bool
    generation: str


class ProviderPlan(Contract):
    evidence_ids: list[str] = Field(min_length=1, max_length=8)


class GeneratedClaim(Contract):
    evidence_id: str = Field(pattern=r"^E[0-9]+$")
    text: str = Field(min_length=1, max_length=800)


class GeneratedSummary(Contract):
    claims: list[GeneratedClaim] = Field(min_length=1, max_length=2)

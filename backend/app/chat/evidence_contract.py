"""Bind every accepted documentary statement to trusted archive evidence."""

from dataclasses import dataclass
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field

from app.knowledge.disclosure import restricted_passage
from app.knowledge.retrieval import EvidenceResult


class Verdict(StrEnum):
    DIRECT = "direct"
    RELATED = "related"
    PARTIAL = "partial"
    CONTRADICTORY = "contradictory"
    INSUFFICIENT = "insufficient"
    INAPPLICABLE = "inapplicable"


@dataclass(frozen=True)
class EvidenceItem:
    identifier: str
    relationship: str
    statement: str
    qualification: str | None
    row: EvidenceResult

    @property
    def text(self):
        return self.qualification or self.statement

    def model_payload(self):
        cite = self.row.citations[0]
        return {
            "id": self.identifier,
            "relationship": self.relationship,
            "text": self.text,
            "source_title": cite.title,
            "source_version": cite.version,
            "year": cite.academic_year,
            "programme": self.row.programme,
            "qualification": self.qualification,
        }


class ProposedClaim(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)
    evidence_id: str = Field(pattern=r"^E[1-9][0-9]?$", max_length=3)
    text: str = Field(min_length=1, max_length=720)


def build_evidence(identifier, relationship, row, statement, *, qualification=None):
    """Use only original text already recovered from an eligible cited record."""
    if not row.content or len(row.citations) != 1:
        return None
    cite = row.citations[0]
    final = qualification or statement
    if (
        not cite.active
        or not statement.strip()
        or statement not in final
        or final not in row.content
        or len(final) > 720
        or "://" in final
        or restricted_passage(row.content, cite.url)
    ):
        return None
    return EvidenceItem(identifier, relationship, statement, qualification, row)


def verify_claim(proposed, indexed, *, relationship, academic_year=None):
    item = indexed.get(proposed.evidence_id)
    if item is None:
        return Verdict.INSUFFICIENT
    cite = item.row.citations[0]
    if (
        item.relationship != relationship
        or not cite.active
        or academic_year
        and cite.academic_year != academic_year
    ):
        return Verdict.INAPPLICABLE
    if item.row.verification == "CONFLICTING":
        return Verdict.CONTRADICTORY
    offered = " ".join(proposed.text.split())
    if offered == " ".join(item.text.split()):
        return Verdict.DIRECT
    if item.qualification and offered == " ".join(item.statement.split()):
        return Verdict.PARTIAL
    # A similar or paraphrased sentence needs a separately qualified verifier.
    return Verdict.RELATED

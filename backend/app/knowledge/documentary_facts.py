"""Transactionally admit and reread reviewed claims with exact archive spans."""

import argparse
import json
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from .common import stable_id
from .disclosure import restricted_passage
from .retrieval import (
    CITATION_SELECT,
    EVIDENCE_JOIN,
    Citation,
    EvidenceResult,
    SearchFilters,
    query_conditions,
)


class FactCandidate(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    evidence_id: str = Field(pattern=r"^[0-9a-f]{64}$")
    subject: str = Field(min_length=1, max_length=200)
    relationship: str = Field(pattern=r"^[a-z][a-z0-9_]{1,70}$")
    quote: str = Field(min_length=3, max_length=720)
    programme: str | None = None
    department: str | None = None
    academic_year: str | None = None
    conditions: tuple[str, ...] = ()
    exceptions: tuple[str, ...] = ()
    review_basis: str | None = None


def import_candidates(engine, candidates):
    written = 0
    with engine.begin() as db:
        for item in candidates:
            row = (
                db.execute(
                    text(f"""SELECT c.body, r.url, v.academic_year, r.source_id
                FROM kb_evidence e JOIN kb_chunk c ON c.id=e.chunk_id {EVIDENCE_JOIN}
                WHERE e.id=:id AND e.active AND c.active AND v.active AND v.review_status <> 'WITHHELD'"""),
                    {"id": item.evidence_id},
                )
                .mappings()
                .one_or_none()
            )
            if (
                row is None
                or row["source_id"] != "MMCOE"
                or restricted_passage(row["body"], row["url"])
            ):
                raise ValueError("Catalogue source is unavailable or ineligible")
            if row["body"].count(item.quote) != 1 or (
                item.academic_year and item.academic_year != row["academic_year"]
            ):
                raise ValueError("Catalogue quote or year does not match the archived version")
            if any(x not in item.quote for x in (*item.conditions, *item.exceptions)):
                raise ValueError("Catalogue qualification must accompany the original quote")
            start = row["body"].index(item.quote)
            fields = item.model_dump(exclude={"quote"})
            fields.update(
                id=stable_id(item.evidence_id, item.relationship, start, start + len(item.quote)),
                statement=item.quote,
                span_start=start,
                span_end=start + len(item.quote),
                conditions=list(item.conditions),
                exceptions=list(item.exceptions),
                status="VERIFIED" if item.review_basis else "PENDING",
                eligible=bool(item.review_basis),
            )
            written += db.execute(
                text("""INSERT INTO kb_documentary_fact
                (id, evidence_id, subject, relationship, statement, programme, department, academic_year,
                 span_start, span_end, conditions, exceptions, review_basis, status, disclosure_eligible)
                VALUES (:id, :evidence_id, :subject, :relationship, :statement, :programme, :department,
                        :academic_year, :span_start, :span_end, :conditions, :exceptions, :review_basis,
                        :status, :eligible)
                ON CONFLICT (id) DO UPDATE SET
                    subject=EXCLUDED.subject, programme=EXCLUDED.programme,
                    department=EXCLUDED.department, academic_year=EXCLUDED.academic_year,
                    conditions=EXCLUDED.conditions, exceptions=EXCLUDED.exceptions,
                    review_basis=EXCLUDED.review_basis, status=EXCLUDED.status,
                    disclosure_eligible=EXCLUDED.disclosure_eligible
                WHERE kb_documentary_fact.status='PENDING' AND EXCLUDED.status='VERIFIED'"""),
                fields,
            ).rowcount
    return written


def lookup_catalogue(
    engine, relationship, filters: SearchFilters, *, programme=None, department=None
):
    """Return approved claims; ties with divergent statements fall through to source review."""
    where, args = query_conditions(filters)
    try:
        with engine.connect() as db:
            rows = list(
                db.execute(
                    text(f"""SELECT {CITATION_SELECT}, c.id, c.body,
                    f.statement, f.span_start, f.span_end
                FROM kb_documentary_fact f JOIN kb_evidence e ON e.id=f.evidence_id
                JOIN kb_chunk c ON c.id=e.chunk_id {EVIDENCE_JOIN}
                WHERE f.relationship=:relationship AND f.status='VERIFIED' AND f.disclosure_eligible
                    AND (f.programme IS NULL OR f.programme=CAST(:programme AS text))
                    AND (f.department IS NULL OR f.department=CAST(:department AS text))
                    AND (f.academic_year IS NULL OR f.academic_year=CAST(:year_scope AS text))
                    AND c.active AND {where}
                ORDER BY v.id, e.id LIMIT 12"""),
                    {
                        **args,
                        "relationship": relationship,
                        "programme": programme,
                        "department": department,
                        "year_scope": filters.academic_year,
                    },
                ).mappings()
            )
    except SQLAlchemyError:
        return []
    return [
        EvidenceResult(
            id=row["id"],
            type="chunk",
            verification=row["review_status"],
            academic_year=row["academic_year"],
            content=row["statement"],
            citations=[Citation.model_validate(row)],
        )
        for row in rows
        if row["body"][row["span_start"] : row["span_end"]] == row["statement"]
        and not restricted_passage(row["body"], row["url"])
    ]


def main():
    from .__main__ import connect

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    args = parser.parse_args()
    candidates = TypeAdapter(list[FactCandidate]).validate_python(
        json.loads(args.manifest.read_bytes())
    )
    engine = connect()
    try:
        print(
            json.dumps(
                {"candidates": len(candidates), "written": import_candidates(engine, candidates)}
            )
        )
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()

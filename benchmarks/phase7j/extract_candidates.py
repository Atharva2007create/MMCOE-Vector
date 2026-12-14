"""Propose review-only documentary facts from the retained official archive."""

import argparse
from pathlib import Path

from app.chat.claim_evidence import Sufficiency, select_claim
from app.chat.document_support import EvidenceRequirement
from app.ingestion.__main__ import save
from app.knowledge.__main__ import connect
from app.knowledge.disclosure import restricted_passage
from app.knowledge.documentary_facts import FactCandidate
from app.knowledge.retrieval import CITATION_SELECT, EVIDENCE_JOIN, Citation, EvidenceResult
from sqlalchemy import text

RECIPES = (
    (
        "MMCOE hostel amenities",
        "hostel_fire_protection",
        r"hostel",
        r"fire protection|fire fighting",
    ),
    (
        "MMCOE institutional profile",
        "college_establishment",
        r"about mmcoe|institutional profile",
        r"(?:inception|established).{0,40}(?:19|20)\d{2}",
    ),
    (
        "MMCOE International Relations Cell",
        "irc_masterclasses",
        r"international relations cell",
        r"\bmaster\s*classes?\b",
    ),
    (
        "MMCOE International Relations Cell",
        "irc_industry_projects",
        r"international relations cell",
        r"\bindustry projects?\b",
    ),
    (
        "MMCOE International Relations Cell",
        "irc_profile_building",
        r"international relations cell",
        r"\bprofile building\b",
    ),
)


def extract(engine):
    candidates = []
    with engine.connect() as db, db.begin():
        db.execute(text("SET TRANSACTION READ ONLY"))
        for subject, relationship, identity, clause in RECIPES:
            requirement = EvidenceRequirement(identity, relationship.replace("_", " "), (clause,))
            rows = db.execute(
                text(f"""SELECT {CITATION_SELECT}, e.id AS evidence_id, c.id, c.body
                FROM kb_evidence e JOIN kb_chunk c ON c.id=e.chunk_id {EVIDENCE_JOIN}
                WHERE v.active AND e.active AND c.active AND v.review_status <> 'WITHHELD'
                AND r.source_id='MMCOE' AND v.title ~* :entity
                ORDER BY v.id, e.id LIMIT 200"""),
                {"entity": identity},
            ).mappings()
            for row in rows:
                if restricted_passage(row["body"], row["url"]):
                    continue
                evidence = EvidenceResult(
                    id=row["id"],
                    type="chunk",
                    verification=row["review_status"],
                    content=row["body"],
                    citations=[Citation.model_validate(row)],
                )
                claim = select_claim([evidence], requirement.search_terms, requirement=requirement)
                if (
                    not claim
                    or claim.sufficiency != Sufficiency.DIRECT
                    or row["body"].count(claim.verified_text) != 1
                ):
                    continue
                candidates.append(
                    FactCandidate(
                        evidence_id=row["evidence_id"],
                        subject=subject,
                        relationship=relationship,
                        quote=claim.verified_text,
                        academic_year=row["academic_year"],
                        conditions=(claim.conditions,) if claim.conditions else (),
                    ).model_dump(mode="json")
                )
    return candidates


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    db = connect()
    try:
        result = extract(db)
        save(args.output, result)
        print(f"{len(result)} pending candidates; none published", flush=True)
    finally:
        db.dispose()

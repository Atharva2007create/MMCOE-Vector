"""Documentary access to verified FRA rows already retained by the structured store."""

import re
from dataclasses import dataclass

from sqlalchemy import text

from app.knowledge.disclosure import restricted_passage
from app.knowledge.document_evidence import CandidatePassage, EvidencePackage
from app.knowledge.documentary import Passage
from app.knowledge.retrieval import CITATION_SELECT, EVIDENCE_JOIN, Citation, EvidenceResult
from app.knowledge.retrieval_catalogue import RankedVersion, words

FRA = re.compile(r"\bfra\b|fees?\s+regulat(?:ing|ory)\s+authority|शुल्क\s+नियामक|शुल्क\s+विनियामक")
LOCATE = re.compile(
    r"\b(?:document|report|source|row|table|link|notice|where)\b|ओळ|पंक्ति|तक्ता|दस्तावेज|स्रोत|कुठे|कहाँ"
)


@dataclass(frozen=True)
class RegulatoryScope:
    years: tuple[str, ...]
    programme: str | None


def regulatory_scope(request, profile):
    terms = profile.canonical
    if request.filters.source not in (None, "MAHA_FRA"):
        return None
    if not (request.filters.source == "MAHA_FRA" or FRA.search(terms)):
        return None
    if not (request.document_first or LOCATE.search(terms)):
        return None
    programme = request.filters.programme or profile.explicit.get("programme")
    if programme is None and re.search(r"\bengineering\b|अभियांत्रिकी", terms):
        if re.search(r"\b(?:first year|undergraduate|b\.?\s*tech)\b", terms):
            programme = "B.Tech"
    years = (request.filters.academic_year,) if request.filters.academic_year else profile.years
    return RegulatoryScope(years, programme)


def verified_fee_rows(connection, scope, request):
    filters = request.filters
    rows = connection.execute(
        text(f"""SELECT DISTINCT ON (v.id, e.id) {CITATION_SELECT},
            v.document_id, e.id, f.academic_year as year, f.programme, f.route, f.status,
            f.details->'as_printed' AS cells
          FROM kb_fact f JOIN kb_evidence e ON e.id=f.evidence_id {EVIDENCE_JOIN}
          WHERE f.active AND e.active AND v.active AND r.source_id='MAHA_FRA'
            AND v.review_status<>'WITHHELD' AND f.status IN ('VERIFIED','CONFLICTING')
            AND f.kind='approved_fee' AND f.institute_code IN ('EN6156','06156','6156')
            AND (NOT :limit_years OR f.academic_year=ANY(CAST(:years AS text[])))
            AND (CAST(:programme AS text) IS NULL OR f.programme=:programme)
            AND (CAST(:route AS text) IS NULL OR f.route=:route)
            AND (CAST(:version AS text) IS NULL OR v.id=:version)
          ORDER BY v.id,e.id,f.status='CONFLICTING' DESC,f.id"""),
        {
            "limit_years": bool(scope.years),
            "years": list(scope.years),
            "programme": scope.programme,
            "route": filters.route,
            "version": filters.version,
        },
    ).mappings()
    documents, passages = {}, []
    for row in rows:
        cells = row["cells"]
        if (
            not isinstance(cells, list)
            or not cells
            or any(not isinstance(cell, str) for cell in cells)
        ):
            continue
        original = " ".join(cells)
        source = Citation.model_validate(row)
        if restricted_passage(original, source.url):
            continue
        evidence = EvidenceResult(
            id=row["id"],
            type="fact",
            verification=row["status"],
            citations=[source],
            academic_year=row["year"],
            programme=row["programme"],
            route=row["route"],
            content=original,
            record={"document_id": row["document_id"], "as_printed": cells},
        )
        status = "conflicting" if row["status"] == "CONFLICTING" else "candidate"
        applicability = "eligible" if scope.years and scope.programme else "scope_unresolved"
        filename_words = set(words(source.title))
        relevance = float(len(filename_words & set(words(request.query))))
        documents[source.version] = RankedVersion(
            source.version, source.url, relevance, relevance, 1
        )
        passages.append(
            CandidatePassage(Passage(evidence, 0, len(original)), relevance, applicability, status)
        )
    ranked = sorted(documents.values(), key=lambda item: (-item.score, item.id))
    passages.sort(key=lambda item: (-item.relevance, item.evidence.key))
    availability = "available" if passages else "year_unavailable" if scope.years else "no_match"
    return EvidencePackage(availability, ranked, passages[:24])

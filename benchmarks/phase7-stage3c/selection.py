"""Select separately ranked archive spans with provenance-aware deduplication."""

from app.chat.phase7_evaluate import fold
from app.knowledge.document_evidence import CandidatePassage


def provenance(passage):
    source, row = passage.source, passage.row
    return (
        source.version,
        source.page,
        source.section,
        source.table_no,
        source.row_no,
        source.academic_year,
        row.programme,
        row.route,
        row.verification,
    )


def select_passages(ranked, meaning, limit=24):
    """Discard an exact repeat or an already covered span in the same scope."""
    seen, intervals, selected = set(), {}, []
    for rank, span in enumerate(ranked, 1):
        scope = provenance(span)
        signature = (scope, fold(span.quote))
        parent = (scope, span.row.id)
        covered = intervals.setdefault(parent, [])
        if signature in seen or any(
            left <= span.start and span.end <= right for left, right in covered
        ):
            continue
        seen.add(signature)
        covered.append((span.start, span.end))
        unresolved = (meaning.years and not span.source.academic_year) or meaning.explicit.get(
            "programme"
        )
        selected.append(
            CandidatePassage(
                span,
                1.0 / rank,
                "scope_unresolved" if unresolved else "eligible",
                "conflicting" if span.row.verification == "CONFLICTING" else "candidate",
            )
        )
        if len(selected) == limit:
            break
    return selected


def selected_overlaps(items):
    """Count substantial geometric overlap separately from actual redundancy."""
    groups, substantial, duplicates = {}, 0, 0
    for item in items:
        span = item.evidence
        scope = provenance(span)
        prior = groups.setdefault(scope, [])
        quote = fold(span.quote)
        duplicate, overlap = False, False
        for other, original in prior:
            duplicate |= quote == original
            if span.row.id == other.row.id:
                common = min(span.end, other.end) - max(span.start, other.start)
                overlap |= 2 * common >= min(span.end - span.start, other.end - other.start)
        duplicates += duplicate
        substantial += overlap
        prior.append((span, quote))
    return {"exact_duplicate_windows": duplicates, "substantially_overlapping_windows": substantial}

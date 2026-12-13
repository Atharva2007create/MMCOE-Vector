"""Rank archived document versions before choosing passages from each parent."""

import re

from sqlalchemy import text

DOCUMENT_IDENTITIES = {
    "funded projects": r"funded projects?|research grants?",
    "faculty publications": r"faculty publications?|research publications?",
    "patents": r"\mpatents?\M",
    "departmental library": r"departmental library",
    "placement announcements": r"placement announcements?|placement notices?",
    "industry connect partners": r"industry connect partners?",
    "consultancy": r"\mconsultancy\M",
}
DEPARTMENT_PATHS = {
    "Electronics and Telecommunication Engg": "e-tc",
    "Artificial Intelligence and Data Science": "ai-ds",
    "Computer Engineering": "computer",
    "Electrical Engineering": "electrical",
    "Mechanical Engineering": "mechanical",
    "Information Technology": "information-technology",
}


def ranked_passages(connection, params, where, evidence_join, active):
    # The parent catalogue uses the existing resource, document and version keys.
    # Title and URL distinguish sibling versions even when they share a chunk.
    sql = f"""
        WITH labels AS (
            SELECT v.id, v.document_id,
                to_tsvector('english', v.title || ' ' ||
                    regexp_replace(split_part(r.url, '?', 1), '^https?://[^/]+', '') ||
                    ' ' || coalesce(v.academic_year, '')) AS label,
                r.source_id
            FROM kb_version v JOIN kb_resource r ON r.id=v.resource_id
            WHERE v.active AND v.review_status <> 'WITHHELD'
                AND r.source_id=ANY(CAST(:catalog_sources AS text[]))
        ), terms AS (
            SELECT term FROM unnest(
                tsvector_to_array(to_tsvector('english', :catalog_query))
            ) term
        ), hits AS (
            SELECT l.id, l.document_id, l.source_id,
                ln(1.0 + 100.0 / count(*) OVER (PARTITION BY t.term)) weight
            FROM labels l JOIN terms t ON t.term = ANY(tsvector_to_array(l.label))
        ), parents AS (
            SELECT DISTINCT ON (document_id) id, document_id,
                sum(weight) * CASE WHEN source_id=:authority THEN 1.18 ELSE 1 END AS rank
            FROM hits GROUP BY id, document_id, source_id
            ORDER BY document_id, rank DESC, id
        ), shortlisted AS (
            SELECT p.id, p.rank
            FROM parents p
            WHERE EXISTS (
                SELECT 1 FROM kb_evidence e {evidence_join}
                WHERE v.id=p.id AND {where} AND e.chunk_id IS NOT NULL
            )
            ORDER BY rank DESC, document_id LIMIT :catalog_limit
        ), body_query AS (
            SELECT to_tsquery('english', string_agg(quote_literal(term), ' | ')) AS tokens FROM terms
        )
        SELECT chosen.id
        FROM shortlisted s CROSS JOIN body_query q CROSS JOIN LATERAL (
            SELECT c.id, ts_rank_cd(to_tsvector('english', c.body) ||
                setweight(to_tsvector('english', coalesce(e.section,'')), 'A'), q.tokens) AS rank
            FROM kb_evidence e JOIN kb_chunk c ON c.id=e.chunk_id {evidence_join}
            WHERE v.id=s.id AND {where} AND {active}
            ORDER BY rank DESC, e.page NULLS FIRST, e.row_no NULLS FIRST, c.id
            LIMIT 2
        ) chosen
        ORDER BY s.rank DESC, s.id, chosen.rank DESC, chosen.id
    """
    return list(dict.fromkeys(connection.scalars(text(sql), params)))


def title_year_pattern(year):
    start, end = year.split("-")
    return rf"\m{re.escape(start)}[[:space:]]*[-–—/][[:space:]]*(?:20)?{re.escape(end)}\M"

"""Metadata ranking in bounded statements under the existing retrieval deadline."""

from sqlalchemy import text

BATCH_SIZE = 256


def rank_metadata(connection, params, where, evidence_join, active):
    scope = list(
        connection.execute(
            text(f"""WITH labels AS MATERIALIZED (
                SELECT v.id, lower(v.title) AS title,
                  replace(lower(regexp_replace(split_part(r.url,'?',1), '^https?://[^/]+', '')),
                    'e-tc', 'electronics telecommunication') AS path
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
                JOIN kb_chunk c ON c.id=e.chunk_id {evidence_join}
                WHERE {where} AND {active}
            ), top_documents AS (
                SELECT document_id, max(title_score) AS title_score FROM scoped
                GROUP BY document_id ORDER BY title_score DESC, document_id LIMIT :candidate
            )
            SELECT t.document_id, e.id, e.page, e.row_no, e.section
            FROM top_documents t JOIN scoped e USING (document_id, title_score)
            ORDER BY t.title_score DESC,t.document_id"""),
            params,
        )
    )
    if not scope:
        return []
    winners = []
    for offset in range(0, len(scope), BATCH_SIZE):
        documents, chunks, pages, rows, sections = zip(
            *scope[offset : offset + BATCH_SIZE], strict=True
        )
        winners.extend(
            connection.execute(
                text("""WITH scored AS (
                    SELECT i.document_id, i.id, i.page, i.row_no,
                      ts_rank_cd(c.search_vector || setweight(to_tsvector('simple', coalesce(i.section,'')), 'A'),
                        websearch_to_tsquery('simple', array_to_string(CAST(:metadata_terms AS text[]), ' OR '))) AS relevance
                    FROM unnest(CAST(:documents AS text[]), CAST(:chunks AS text[]),
                        CAST(:pages AS int[]), CAST(:rows AS int[]), CAST(:sections AS text[]))
                        AS i(document_id, id, page, row_no, section)
                    JOIN kb_chunk c ON c.id=i.id
                )
                SELECT DISTINCT ON (document_id) document_id,id,page,row_no,relevance
                FROM scored ORDER BY document_id,relevance DESC,page NULLS FIRST,row_no NULLS FIRST,id"""),
                {
                    "documents": list(documents),
                    "chunks": list(chunks),
                    "pages": list(pages),
                    "rows": list(rows),
                    "sections": list(sections),
                    "metadata_terms": params["metadata_terms"],
                },
            )
        )
    if len(scope) <= BATCH_SIZE:
        by_document = {row.document_id: row.id for row in winners}
    elif winners:
        documents, chunks, pages, rows, relevance = zip(*winners, strict=True)
        by_document = dict(
            connection.execute(
                text("""SELECT DISTINCT ON (document_id) document_id,id
                    FROM unnest(CAST(:documents AS text[]), CAST(:chunks AS text[]),
                        CAST(:pages AS int[]), CAST(:rows AS int[]), CAST(:ranks AS real[]))
                        AS scored(document_id,id,page,row_no,relevance)
                    ORDER BY document_id,relevance DESC,page NULLS FIRST,row_no NULLS FIRST,id"""),
                {
                    "documents": list(documents),
                    "chunks": list(chunks),
                    "pages": list(pages),
                    "rows": list(rows),
                    "ranks": list(relevance),
                },
            ).all()
        )
    else:
        return []
    return [
        by_document[key]
        for key in dict.fromkeys(row.document_id for row in scope)
        if key in by_document
    ]

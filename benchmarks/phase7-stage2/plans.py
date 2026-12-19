"""Compare original and batched keyword ordering on retained official evidence."""

import json
import re
import subprocess
from pathlib import Path

from app.chat.language import canonical_query
from app.ingestion.__main__ import save
from app.knowledge.__main__ import connect
from app.knowledge.retrieval import (
    COMMON_METADATA,
    EVIDENCE_JOIN,
    METADATA_WORD,
    TOPIC_FAMILY,
    KnowledgeService,
    SearchFilters,
    document_keywords,
    query_conditions,
    rank_broad_keywords,
)
from run import ROOT, library_version, load_exposed
from sqlalchemy import text

BEFORE = """SELECT c.id FROM kb_chunk c JOIN ({eligible}) allowed ON allowed.chunk_id=c.id,
    plainto_tsquery('simple', :lexical) AS all_words,
    (SELECT to_tsquery('simple', string_agg(quote_literal(term), ' | ')) AS tokens
     FROM unnest(tsvector_to_array(to_tsvector('simple', :lexical))) term) AS any_words
    WHERE {active} AND c.search_vector @@ any_words.tokens
    ORDER BY (c.search_vector @@ all_words) DESC, ts_rank_cd(c.search_vector, any_words.tokens) DESC,
        c.id LIMIT :candidate"""


class RecordAfter:
    def __init__(self, connection):
        self.connection = connection
        self.reads = []

    def execute(self, statement, parameters):
        result = self.connection.execute(statement, parameters)
        self.reads.append((statement, parameters, result.rowcount))
        return result

    def scalars(self, statement, parameters):
        return self.execute(statement, parameters).scalars()


def plan(connection, statement, params):
    return connection.scalar(
        text("EXPLAIN (ANALYZE, BUFFERS, TIMING OFF, FORMAT JSON) " + str(statement)),
        params,
    )[0]


def metadata_plan(connection, query, topic, conditions, active):
    path = "backend/app/knowledge/retrieval.py"
    before = subprocess.check_output(
        ["git", "show", "4b07aac:" + path], cwd=ROOT, text=True, encoding="utf-8"
    )
    after = (ROOT / path).read_text(encoding="utf-8")
    keywords, _ = document_keywords(query, topic)
    metadata_terms = sorted(set(METADATA_WORD.findall(keywords)) - COMMON_METADATA)
    params = {
        "metadata_terms": metadata_terms,
        "authority": TOPIC_FAMILY.get(topic),
        "candidate": 30,
    }
    ordered_ids = []
    measurements = {}
    for name, source in (("before", before), ("after", after)):
        sql = re.search(
            r'text\(f"""(WITH labels AS .*?LIMIT :candidate)"""\)', source, re.DOTALL
        )
        assert sql is not None, name
        statement = text(
            sql.group(1).format(
                EVIDENCE_JOIN=EVIDENCE_JOIN, where_metadata=conditions, active=active
            )
        )
        ordered_ids.append(list(connection.scalars(statement, params)))
        measurements[name] = plan(connection, statement, params)
    assert ordered_ids[0] == ordered_ids[1]
    return {
        "ordered_ids_equal": True,
        "candidate_count": len(ordered_ids[0]),
        **measurements,
    }


def main(output):
    frozen = load_exposed()
    probes = [
        (r["id"], canonical_query(r["query"]), r["expect"].get("retrieval_topic"))
        for r in frozen
        if r["id"] in {"grounding-12", "grounding-37", "documents-36"}
    ]
    historical = ROOT / "benchmarks/phase7/scenarios.jsonl"
    with historical.open("rb") as handle:
        for line in handle:
            if b'"F05"' in line:
                row = json.loads(line)
                probes.append(("F05", canonical_query(row["query"]), "institution"))
                break
    probes.extend(
        [
            ("single-term", "library", "institution"),
            ("regulated-fees", "approved tuition development fee", "regulated_fee"),
            ("no-match", "xylophonentropyzyq", None),
        ]
    )
    lookup = SearchFilters()
    where, params = query_conditions(lookup)
    eligible = (
        f"SELECT DISTINCT e.chunk_id FROM kb_evidence e {EVIDENCE_JOIN} WHERE {where}"
    )
    active = "c.active"
    engine = connect()
    results = []
    try:
        with engine.connect() as connection:
            connection.execute(
                text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
            )
            # The before EXPLAIN needs to finish even where the live two-second limit cancels it.
            connection.execute(text("SET LOCAL statement_timeout='12s'"))
            for identifier, query, topic in probes:
                lexical, _ = document_keywords(query, topic)
                binds = {**params, "lexical": lexical, "candidate": 30}
                original = text(BEFORE.format(eligible=eligible, active=active))
                old = list(connection.scalars(original, binds))
                capture = RecordAfter(connection)
                new = rank_broad_keywords(capture, eligible, active, binds)
                assert old == new, identifier
                raw_after = [
                    plan(connection, statement, values)
                    for statement, values, _ in capture.reads
                ]
                raw_before = plan(connection, original, binds)
                results.append(
                    {
                        "case": identifier,
                        "ordered_ids_equal": old == new,
                        "candidate_count": len(old),
                        "after_match_count": capture.reads[0][2],
                        "before": raw_before,
                        "after": raw_after,
                    }
                )
                print(
                    identifier,
                    len(old),
                    round(raw_before["Execution Time"], 1),
                    round(sum(r["Execution Time"] for r in raw_after), 1),
                    round(max(r["Execution Time"] for r in raw_after), 1),
                    flush=True,
                )
                save(output, {"keyword": results})
            _, query, topic = next(r for r in probes if r[0] == "grounding-12")
            metadata = metadata_plan(connection, query, topic, where, active)
            print(
                "metadata",
                metadata["candidate_count"],
                metadata["before"]["Execution Time"],
                metadata["after"]["Execution Time"],
                flush=True,
            )
        version = library_version(engine)
        pinned = KnowledgeService(engine).passages_in_versions(
            [version], lookup, "reading hall"
        )
        assert pinned.results
        save(
            output,
            {
                "keyword": results,
                "metadata": metadata,
                "pinned": {
                    "status": pinned.availability,
                    "version": version,
                    "count": len(pinned.results),
                },
            },
        )
    finally:
        engine.dispose()


if __name__ == "__main__":
    import sys

    main(Path(sys.argv[1]))

import json
import logging
import os
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError

from app.core.settings import Settings
from app.knowledge.embeddings import DIMENSIONS, MODEL_ID, vector_literal
from app.knowledge.execution import borrow_chat_connection, execute_read
from app.knowledge.retrieval import KnowledgeService, SearchFilters, SearchRequest, SearchResponse
from app.knowledge.store import record_conflicts
from app.main import create_app


@pytest.mark.integration
def test_retrieval_recovers_after_cancellation_and_disconnect(caplog):
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("TEST_DATABASE_URL must target a disposable PostgreSQL test database")
    engine = create_engine(url, pool_size=1, max_overflow=0, pool_timeout=0.1, pool_pre_ping=True)
    control_engine = create_engine(url)
    unavailable = SearchResponse(availability="service_unavailable")
    empty = SearchResponse(availability="no_match")
    failed_pid = None

    def cancel(read):
        read.execute(text("SET LOCAL statement_timeout='25ms'"), {})
        read.execute(text("SELECT pg_sleep(0.25)"), {})

    def lookup(read):
        assert read.execute(text("SELECT 1"), {}).scalar_one() == 1
        return empty

    def interrupt_once(read):
        nonlocal failed_pid
        if failed_pid is None:
            failed_pid = read.execute(text("SELECT pg_backend_pid()"), {}).scalar_one()
            with control_engine.connect() as control:
                assert control.scalar(
                    text("SELECT pg_terminate_backend(:pid)"), {"pid": failed_pid}
                )
        else:
            assert read.execute(text("SELECT pg_backend_pid()"), {}).scalar_one() != failed_pid
        return lookup(read)

    try:
        with caplog.at_level(logging.INFO, logger="mmcoe.retrieval"):
            with engine.begin() as outer, borrow_chat_connection(outer):
                assert execute_read(engine, "keyword", cancel, unavailable) == unavailable
                assert outer.scalar(text("SELECT 1")) == 1
                assert outer.scalar(text("SHOW statement_timeout")) != "25ms"
                assert execute_read(engine, "keyword", lookup, unavailable) == empty
            assert engine.pool.checkedout() == 0
            assert execute_read(engine, "hybrid", interrupt_once, unavailable) == empty
            assert engine.pool.checkedout() == 0
        events = [
            json.loads(row.message) for row in caplog.records if row.name == "mmcoe.retrieval"
        ]
        cancelled, missing, recovered = events
        assert cancelled["attempts"][0]["category"] == "statement_timeout"
        assert cancelled["attempts"][0]["sqlstate"] == "57014"
        assert cancelled["retry_count"] == missing["retry_count"] == 0
        assert missing["status"] == "no_match"
        assert recovered["retry_count"] == 1
        assert recovered["attempts"][0]["category"] == "connection_failure"
        assert recovered["status"] == "no_match"
        assert "pg_sleep" not in caplog.text and "pg_backend_pid" not in caplog.text
    finally:
        engine.dispose()
        control_engine.dispose()


@pytest.mark.integration
def test_migrate_connect_and_verify_vector(monkeypatch):
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("TEST_DATABASE_URL must target a disposable PostgreSQL test database")
    monkeypatch.setenv("DATABASE_URL", url)
    config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    command.upgrade(config, "head")
    command.upgrade(config, "head")
    with TestClient(create_app(Settings(app_env="test"))) as client:
        assert client.get("/ready").json() == {"status": "ready", "database_ready": True}
        assert client.get("/api/v1/status").json()["database_ready"] is True
        with client.app.state.engine.connect() as connection:
            assert (
                connection.scalar(text("SELECT version_num FROM alembic_version"))
                == "0005_documentary_facts"
            )
            version = connection.scalar(
                text("SELECT extversion FROM pg_extension WHERE extname='vector'")
            )
            assert version
            assert connection.scalar(text("SELECT '[1,2]'::vector <-> '[4,6]'::vector")) == 5


@pytest.mark.integration
def test_phase_2_postgres_evidence_retrieval_and_rollback(monkeypatch):
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("TEST_DATABASE_URL must target a disposable PostgreSQL test database")
    monkeypatch.setenv("DATABASE_URL", url)
    command.upgrade(Config(str(Path(__file__).resolve().parents[1] / "alembic.ini")), "head")

    class FixtureEncoder:
        def encode(self, values, prefix="passage"):
            return [[1.0] + [0.0] * (DIMENSIONS - 1) for _ in values]

    statements = [
        "INSERT INTO kb_source VALUES ('MAHA_CET', 'CET Cell', 'https://cetcell.mahacet.org/')",
        "INSERT INTO kb_resource VALUES ('r1', 'MAHA_CET', 'https://cetcell.mahacet.org/test-fixture', 'collected')",
        "INSERT INTO kb_document VALUES ('d1', 'hash', '2026-27', 'pdf')",
        """INSERT INTO kb_version (id, resource_id, document_id, artifact_id, extracted_hash, extracted_path,
            final_url, title, academic_year, retrieved_at, active, review_status)
            VALUES ('v1', 'r1', 'd1', 'official', 'hash', 'data/extracted/fixture.json',
            'https://cetcell.mahacet.org/test-fixture', 'Computer Engineering CAP Intake', '2026-27', now(), true, 'VERIFIED')""",
        """INSERT INTO kb_chunk (id, document_id, content_hash, body, search_text, processing_version, active, tokens)
            VALUES ('c1', 'd1', 'hash', 'Computer Engineering CAP intake 0615624510',
            'computer engineering cap intake 0615624510', 'fixture', true, 9)""",
        "INSERT INTO kb_evidence VALUES ('e1', 'v1', 'c1', 96, 'All India', 1, 22, true)",
        """INSERT INTO kb_fact (id, logical_id, evidence_id, kind, programme, academic_year, route, round,
            institute_code, choice_code, amount, unit, status, active, details)
            VALUES ('f1', 'logical', 'e1', 'cutoff', 'B.Tech', '2026-27', 'CAP', '1', '06156',
            '0615624510', 90.1234675, 'PERCENTILE', 'VERIFIED', true, '{}')""",
    ]
    with TestClient(create_app(Settings(app_env="test"))) as client:
        engine = client.app.state.engine
        assert isinstance(client.app.state.knowledge, KnowledgeService)
        with engine.begin() as connection:
            for statement in statements:
                connection.execute(text(statement))
            connection.execute(
                text("INSERT INTO kb_embedding VALUES ('c1', :model, CAST(:v AS vector))"),
                {"model": MODEL_ID, "v": vector_literal(FixtureEncoder().encode(["fixture"])[0])},
            )
            assert (
                connection.scalar(
                    text("SELECT vector_dims(embedding) FROM kb_embedding WHERE chunk_id='c1'")
                )
                == DIMENSIONS
            )
            assert (
                connection.scalar(
                    text(
                        "SELECT count(*) FROM pg_indexes WHERE indexname IN ('kb_chunk_fts', 'kb_embedding_cosine')"
                    )
                )
                == 2
            )

        service = KnowledgeService(engine, FixtureEncoder())
        try:
            for mode in ("keyword", "semantic", "hybrid"):
                response = service.search(
                    SearchRequest(
                        query="Computer Engineering 0615624510",
                        mode=mode,
                        rerank_metadata=mode == "hybrid",
                        filters=SearchFilters(academic_year="2026-27"),
                    )
                )
                assert response.results[0].id == "c1"
                assert response.results[0].citations[0].page == 96
            with engine.begin() as connection:
                connection.execute(
                    text(
                        "UPDATE kb_version SET title='2026–27 CET exam commencement press release' WHERE id='v1'"
                    )
                )
            exam_query = SearchRequest(
                query="Computer Engineering",
                mode="keyword",
                filters=SearchFilters(academic_year="2026-27"),
            )
            assert service.search(exam_query).results
            admission_query = exam_query.model_copy(
                update={"filters": SearchFilters(academic_year="2026-27", topic="admission")}
            )
            assert service.search(admission_query).availability == "year_unavailable"
            filters = SearchFilters(
                fact_kind="cutoff",
                choice_code="0615624510",
                route="CAP",
                round="1",
                academic_year="2026-27",
            )
            response = service.search(SearchRequest(mode="structured", filters=filters))
            assert response.results[0].record["amount"] == "90.1234675"
            for change in ({"academic_year": "2027-28"}, {"route": "DSE CAP"}, {"round": "2"}):
                assert (
                    service.search(
                        SearchRequest(mode="structured", filters=filters.model_copy(update=change))
                    ).results
                    == []
                )
            with pytest.raises(IntegrityError), engine.begin() as connection:
                connection.execute(
                    text(
                        "INSERT INTO kb_evidence VALUES ('rollback', 'missing', NULL, 1, NULL, NULL, NULL, true)"
                    )
                )
            with pytest.raises(IntegrityError), engine.begin() as connection:
                connection.execute(text(statements[-1]))
            with engine.begin() as connection:
                assert connection.scalar(text("SELECT count(*) FROM kb_fact WHERE id='f1'")) == 1
                assert (
                    connection.scalar(text("SELECT count(*) FROM kb_evidence WHERE id='rollback'"))
                    == 0
                )
                connection.execute(
                    text(statements[-1].replace("'f1'", "'f2'").replace("90.1234675", "90.2234675"))
                )
                assert (
                    connection.scalar(text("SELECT count(*) FROM kb_fact WHERE status='VERIFIED'"))
                    == 2
                )
                record_conflicts(connection)
                assert (
                    connection.scalar(text("SELECT kind FROM kb_issue WHERE id='conflict:logical'"))
                    == "discrepancy"
                )
            conflict = service.search(SearchRequest(mode="structured", filters=filters))
            assert conflict.availability == "conflicting"
            assert {row.record["amount"] for row in conflict.results} == {
                "90.1234675",
                "90.2234675",
            }
            # Exact hybrid requests keep authoritative contradictory facts separate from prose.
            exact_hybrid = service.search(
                SearchRequest(
                    query="What was the round 1 cutoff for choice code 0615624510?", filters=filters
                )
            )
            assert exact_hybrid.availability == "conflicting"
            assert {row.id for row in exact_hybrid.results} == {"f1", "f2"}
            missing_hybrid = service.search(
                SearchRequest(
                    query="What was the round 2 cutoff for choice code 0615624510?",
                    filters=filters.model_copy(update={"round": "2"}),
                )
            )
            assert missing_hybrid.availability == "year_unavailable"
            assert missing_hybrid.results == []
        finally:
            with engine.begin() as connection:
                for table, identifier in (
                    ("issue", "conflict:logical"),
                    ("fact", "f1"),
                    ("fact", "f2"),
                    ("evidence", "e1"),
                    ("embedding", "c1"),
                    ("chunk", "c1"),
                    ("version", "v1"),
                    ("document", "d1"),
                    ("resource", "r1"),
                    ("source", "MAHA_CET"),
                ):
                    field = "chunk_id" if table == "embedding" else "id"
                    connection.execute(
                        text(f"DELETE FROM kb_{table} WHERE {field}=:id"), {"id": identifier}
                    )

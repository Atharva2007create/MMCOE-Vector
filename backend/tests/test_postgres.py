import os
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.core.settings import Settings
from app.main import create_app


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
                connection.scalar(text("SELECT version_num FROM alembic_version")) == "0001_vector"
            )
            version = connection.scalar(
                text("SELECT extversion FROM pg_extension WHERE extname='vector'")
            )
            assert version
            assert connection.scalar(text("SELECT '[1,2]'::vector <-> '[4,6]'::vector")) == 5

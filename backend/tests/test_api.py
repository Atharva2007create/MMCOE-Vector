import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.core.settings import Settings
from app.main import create_app


@pytest.fixture
def client(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("POSTGRES_PASSWORD", raising=False)
    with TestClient(create_app(Settings(app_env="test"))) as test_client:
        yield test_client


def test_health_and_startup(client):
    assert client.app.state.engine is None
    assert client.get("/health").json() == {"status": "ok"}
    assert "/api/v1/status" in client.get("/openapi.json").json()["paths"]


def test_missing_db(client):
    response = client.get("/ready")
    assert response.status_code == 503
    assert response.json() == {"status": "unavailable", "database_ready": False}


def test_status(client):
    assert client.get("/api/v1/status").json() == {
        "name": "MMCOE Vector",
        "version": "0.1.0",
        "environment": "test",
        "phase": 0,
        "status": "unavailable",
        "database_ready": False,
    }


def test_standard_error(client):
    response = client.get("/absent")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "http_404"
    assert response.headers["X-Content-Type-Options"] == "nosniff"


def test_unhandled_error_is_sanitized(client):
    @client.app.get("/failing")
    def failing():
        raise RuntimeError("private diagnostic")

    response = client.get("/failing")
    assert response.status_code == 500
    assert response.json()["error"]["code"] == "internal_error"
    assert "private diagnostic" not in response.text


def test_cors(client):
    allowed = client.get("/health", headers={"Origin": "http://localhost:3000"})
    assert allowed.headers["access-control-allow-origin"] == "http://localhost:3000"
    blocked = client.get("/health", headers={"Origin": "https://other.invalid"})
    assert "access-control-allow-origin" not in blocked.headers
    assert "Retry-After" in allowed.headers["access-control-expose-headers"]
    saved_settings = client.options(
        "/api/v1/chat/conversations/00000000-0000-4000-8000-000000000000/language",
        headers={
            "Origin": "http://127.0.0.1:3000",
            "Access-Control-Request-Method": "PUT",
            "Access-Control-Request-Headers": "Authorization,Content-Type",
        },
    )
    assert saved_settings.status_code == 200
    assert saved_settings.headers["access-control-allow-origin"] == "http://127.0.0.1:3000"


def test_configuration(monkeypatch):
    monkeypatch.setenv("APP_NAME", "Foundation Test")
    assert Settings().app_name == "Foundation Test"
    with pytest.raises(ValidationError):
        Settings(app_env="unknown")
    with pytest.raises(ValidationError):
        Settings(database_url="sqlite:///forbidden")
    with pytest.raises(ValidationError):
        Settings(cors_allowed_origins="*")


def test_database_connection_failure():
    settings = Settings(app_env="test", database_url="postgresql://test:test@127.0.0.1:1/test")
    with TestClient(create_app(settings)) as client:
        assert client.get("/health").status_code == 200
        assert client.get("/ready").status_code == 503

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import OperationalError

import app.ready as ready_module
from app.db.config import DatabaseConfigurationError
from app.main import app


def request():
    with TestClient(app, base_url="http://127.0.0.1") as client:
        return client.get("/ready")


def test_ready_queries_current_schema(monkeypatch, db_engine) -> None:
    monkeypatch.setattr(ready_module, "get_engine", lambda: db_engine)
    response = request()
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok", "schema": "ok"}
    assert response.headers["cache-control"] == "no-store"


def test_stale_migration_is_not_ready(monkeypatch, db_engine) -> None:
    with db_engine.begin() as connection:
        connection.execute(text("UPDATE alembic_version SET version_num='old'"))
    monkeypatch.setattr(ready_module, "get_engine", lambda: db_engine)
    assert request().status_code == 503


@pytest.mark.parametrize("failure", [
    DatabaseConfigurationError("secret never expose"),
    OperationalError("secret query", {}, Exception("secret password")),
])
def test_database_failure_never_leaks_secrets(monkeypatch, failure) -> None:
    def broken():
        raise failure
    monkeypatch.setattr(ready_module, "get_engine", broken)
    response = request()
    assert response.status_code == 503
    assert response.json() == {"status": "unavailable"}
    assert "secret" not in response.text
    with TestClient(app, base_url="http://127.0.0.1") as client:
        assert client.get("/health").status_code == 200


def test_students_disabled_without_local_mode(monkeypatch) -> None:
    monkeypatch.delenv("AGENTAI_LOCAL_TUTOR_MODE", raising=False)
    with TestClient(app, base_url="http://127.0.0.1") as client:
        assert client.post("/students", json={}).status_code == 503
        assert client.post("/ready", json={}).status_code == 405

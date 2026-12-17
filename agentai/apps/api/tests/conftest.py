"""Unit tests use SQLite, NOT a substitute for PostgreSQL integration tests."""
from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic import command
from sqlalchemy import Engine, create_engine, event

from tools.migrate import migration_config


@pytest.fixture
def db_engine(tmp_path: Path) -> Iterator[Engine]:
    engine = create_engine(f"sqlite:///{tmp_path / 'unit-test.db'}")

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(dbapi_connection, _record):
        dbapi_connection.execute("PRAGMA foreign_keys=ON")

    with engine.begin() as connection:
        config = migration_config()
        config.attributes["connection"] = connection
        command.upgrade(config, "head")
    yield engine
    engine.dispose()


@pytest.fixture
def student_client(db_engine: Engine, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    from fastapi.testclient import TestClient
    from sqlalchemy.orm import Session
    from app.db.engine import database_session
    from app.main import app
    from tools.local_owner import initialize_owner

    token_file = tmp_path / "internal-token.txt"
    token_file.write_text("1" * 64, encoding="utf-8")
    monkeypatch.setenv("AGENTAI_LOCAL_TUTOR_MODE", "1")
    monkeypatch.setenv("AGENTAI_INTERNAL_TOKEN_FILE", str(token_file))
    initialize_owner(db_engine)

    def session_override():
        with Session(db_engine) as session:
            yield session

    app.dependency_overrides[database_session] = session_override
    try:
        with TestClient(app, base_url="http://127.0.0.1",
                        headers={"X-AgentAI-Internal": "1" * 64}) as client:
            yield client
    finally:
        app.dependency_overrides.pop(database_session, None)

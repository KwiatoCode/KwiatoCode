import pytest
from sqlalchemy.orm import Session

from app.db.config import DatabaseConfigurationError
from app.db.engine import database_session
from app.db.models import User
from app.local_access import LOCAL_OWNER_ID
from app.main import app


@pytest.mark.parametrize("token", ["", "wrong", "2" * 64, "ą" * 64])
def test_internal_auth(student_client, token):
    # Non-ASCII cannot be sent as an HTTP header; test the dependency directly.
    if not token.isascii():
        from fastapi import HTTPException
        from app.local_access import require_local_tutor
        with pytest.raises(HTTPException) as error:
            require_local_tutor(token)
        assert error.value.status_code == 403
    else:
        assert student_client.get("/students", headers={"X-AgentAI-Internal": token}).status_code == 403


def test_disabled_mode_and_missing_secret(student_client, monkeypatch):
    monkeypatch.setenv("AGENTAI_LOCAL_TUTOR_MODE", "0")
    assert student_client.get("/students").status_code == 503
    monkeypatch.setenv("AGENTAI_LOCAL_TUTOR_MODE", "1")
    monkeypatch.delenv("AGENTAI_INTERNAL_TOKEN_FILE")
    assert student_client.get("/students").status_code == 503


def test_inactive_owner_cannot_read(student_client, db_engine):
    with Session(db_engine) as session:
        user = session.get(User, LOCAL_OWNER_ID)
        assert user is not None
        user.is_active = False
        session.commit()
    assert student_client.get("/students").status_code == 403


def test_database_failure_is_not_empty_list(student_client):
    previous = app.dependency_overrides[database_session]
    def broken():
        raise DatabaseConfigurationError("SECRET DATABASE PASSWORD")
    app.dependency_overrides[database_session] = broken
    try:
        response = student_client.get("/students")
        assert response.status_code == 503 and "SECRET" not in response.text
        assert "items" not in response.json()
    finally:
        app.dependency_overrides[database_session] = previous


def test_contract_matches_schemas():
    from tools.student_contract import render
    text = render()
    for name in ["StudentCreate", "StudentRead", "StudentPage"]:
        assert f"export type {name}" in text
    assert "owner_id" not in text and '"maximum": 10080' in text

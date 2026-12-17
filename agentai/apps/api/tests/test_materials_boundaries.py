from uuid import uuid4
import pytest
from sqlalchemy.orm import Session
from app.db.models import GeneratedArtifact, User
from app.db.engine import database_session
from app.db.config import DatabaseConfigurationError
from app.main import app
from app.local_access import LOCAL_OWNER_ID
from material_samples import material_payload


@pytest.mark.parametrize("changes", [{"title": " "}, {"title": "x" * 151}, {"title": "<script>"},
    {"title": "test\x00"}, {"title": 123}, {"request_id": "oops"}, {"owner_id": str(uuid4())},
    {"status": "READY"}, {"report": {}}, {"approval_status": "APPROVED"}, {"worksheet": {}},
    {"student_id": str(uuid4())}])
def test_invalid_write_does_not_commit(student_client, changes):
    response = student_client.post("/materials", json=material_payload(**changes))
    assert response.status_code == 422 and "szkicu" in response.json()["detail"]
    assert student_client.get("/materials").json()["total"] == 0


@pytest.mark.parametrize("query", ["limit=0", "limit=21", "offset=-1", "offset=1000001", "offset=a"])
def test_query_limits(student_client, query):
    assert student_client.get("/materials?" + query).status_code == 422


def test_foreign_owner_and_missing_ids_are_not_readable(student_client, db_engine):
    own = student_client.post("/materials", json=material_payload()).json()
    with Session(db_engine) as session:
        user = User(display_name="Drugi test")
        session.add(user)
        session.flush()
        row = GeneratedArtifact(owner_id=user.id, title="PRIVATE TITLE", status="DRAFT", content=own["content"])
        session.add(row)
        session.commit()
        foreign = str(row.id)
    for ident in [foreign, str(uuid4())]:
        response = student_client.get(f"/materials/{ident}")
        assert response.status_code == 404 and "PRIVATE" not in response.text
    assert student_client.get("/materials").json()["total"] == 1
    assert student_client.post("/materials", json=material_payload(request_id=foreign)).status_code == 409


def test_auth_and_inactive_owner(student_client, db_engine):
    for path in ["/materials", f"/materials/{uuid4()}"]:
        assert student_client.get(path, headers={"X-AgentAI-Internal": ""}).status_code == 403
    assert student_client.post("/materials", json=material_payload(), headers={"X-AgentAI-Internal": ""}).status_code == 403
    with Session(db_engine) as session:
        user = session.get(User, LOCAL_OWNER_ID)
        user.is_active = False
        session.commit()
    assert student_client.get("/materials").status_code == 403
    assert student_client.post("/materials", json=material_payload()).status_code == 403


def test_database_error_is_not_false_save_or_empty_list(student_client):
    previous = app.dependency_overrides[database_session]
    def broken():
        raise DatabaseConfigurationError("SECRET")
    app.dependency_overrides[database_session] = broken
    try:
        for response in [student_client.get("/materials"), student_client.post("/materials", json=material_payload())]:
            assert response.status_code == 503 and "SECRET" not in response.text
            assert "items" not in response.json()
    finally:
        app.dependency_overrides[database_session] = previous

from uuid import uuid4

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import StudentProfile, User
from app.local_access import LOCAL_OWNER_ID


def payload(**changes):
    return {"request_id": str(uuid4()), "pseudonym": "Zażółć — TEST", "exam_year": 2027,
            "target_percent": 60, "lessons_per_week": 1, "study_minutes_per_week": 120, **changes}


def test_create_commits_and_lists_without_owner(student_client, db_engine):
    data = payload(pseudonym="  Uczeń ŁĄĆ  ")
    response = student_client.post("/students", json=data)
    assert response.status_code == 201
    student = response.json()
    assert student["pseudonym"] == "Uczeń ŁĄĆ" and "owner_id" not in student
    assert response.headers["cache-control"] == "no-store"
    with Session(db_engine) as session:
        row = session.scalar(select(StudentProfile).where(StudentProfile.pseudonym == "Uczeń ŁĄĆ"))
        assert row is not None and row.owner_id == LOCAL_OWNER_ID
    result = student_client.get("/students").json()
    assert result == {"items": [student], "total": 1, "offset": 0, "limit": 20}


def test_repeat_write_is_idempotent(student_client):
    data = payload()
    first = student_client.post("/students", json=data)
    second = student_client.post("/students", json=data)
    assert (first.status_code, second.status_code) == (201, 200)
    assert first.json() == second.json()
    assert student_client.get("/students").json()["total"] == 1
    assert student_client.post("/students", json={**data, "target_percent": 70}).status_code == 409


def test_pagination_and_owner_isolation(student_client, db_engine):
    for i in range(3):
        assert student_client.post("/students", json=payload(pseudonym=f"Test {i}")).status_code == 201
    with Session(db_engine) as session:
        other = User(display_name="Drugi TEST")
        session.add(other)
        session.flush()
        foreign = StudentProfile(owner_id=other.id, pseudonym="Niewidoczny TEST", exam_year=2027)
        session.add(foreign)
        session.commit()
        foreign_id = str(foreign.id)
    page = student_client.get("/students?offset=1&limit=1").json()
    assert page["total"] == 3 and len(page["items"]) == 1
    assert page["offset"] == 1 and page["limit"] == 1
    assert student_client.post("/students", json=payload(request_id=foreign_id)).status_code == 409
    assert "Niewidoczny" not in student_client.get("/students").text


@pytest.mark.parametrize("changes", [
    {"pseudonym": "  "}, {"pseudonym": "x" * 81}, {"pseudonym": "<script>"},
    {"pseudonym": "test\x00"}, {"pseudonym": 123}, {"exam_year": 2201},
    {"target_percent": 101}, {"target_percent": -1}, {"target_percent": True},
    {"target_percent": 60.1}, {"lessons_per_week": 15}, {"study_minutes_per_week": 10081},
    {"request_id": "not-a-uuid"}, {"owner_id": str(uuid4())}, {"exam_year": "2027"},
])
def test_invalid_fields_do_not_write(student_client, changes):
    assert student_client.post("/students", json=payload(**changes)).status_code == 422
    assert student_client.get("/students").json()["total"] == 0


@pytest.mark.parametrize("query", ["limit=51", "offset=-1", "offset=1000001", "limit=0"])
def test_pagination_limits(student_client, query):
    assert student_client.get(f"/students?{query}").status_code == 422

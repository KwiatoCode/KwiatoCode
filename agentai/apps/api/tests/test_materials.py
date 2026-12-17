from uuid import UUID
from sqlalchemy.orm import Session
from app.db.models import GeneratedArtifact
from app.local_access import LOCAL_OWNER_ID
from material_samples import material_payload


def test_material_is_committed_and_reopened(student_client, db_engine):
    data = material_payload(title="  Żółta karta pracy  ")
    response = student_client.post("/materials", json=data)
    assert response.status_code == 201
    material = response.json()
    assert material["title"] == "Żółta karta pracy"
    assert material["status"] == "DRAFT" and material["validation_status"] == "VERIFIED"
    assert material["content"]["report"]["approval_status"] == "UNAPPROVED"
    assert material["content"]["worksheet"] == data["worksheet"]
    assert "owner_id" not in material and "student_id" not in material
    assert response.headers["cache-control"] == "no-store"
    with Session(db_engine) as session:
        row = session.get(GeneratedArtifact, UUID(data["request_id"]))
        assert row.owner_id == LOCAL_OWNER_ID and row.student_id is None
        assert row.content == material["content"] and row.status == "DRAFT"
    reopened = student_client.get(f"/materials/{data['request_id']}")
    assert reopened.status_code == 200 and reopened.json() == material
    page = student_client.get("/materials").json()
    assert page["total"] == 1 and page["items"] == [{k: v for k, v in material.items() if k != "content"}]


def test_same_request_retries_without_duplicate_or_overwrite(student_client):
    data = material_payload()
    first = student_client.post("/materials", json=data)
    again = student_client.post("/materials", json=data)
    assert (first.status_code, again.status_code) == (201, 200)
    assert first.json() == again.json()
    assert student_client.post("/materials", json={**data, "title": "Inny tytuł"}).status_code == 409
    data["worksheet"]["questions"][0]["answer"] = "x = 999"
    assert student_client.post("/materials", json=data).status_code == 409
    assert student_client.get("/materials").json()["total"] == 1
    assert student_client.get(f"/materials/{data['request_id']}").json() == first.json()


def test_wrong_answer_is_stored_as_unapproved_draft_not_verified(student_client):
    data = material_payload()
    data["worksheet"]["questions"][0]["answer"] = "x = 999"
    result = student_client.post("/materials", json=data)
    assert result.status_code == 201
    material = result.json()
    assert material["status"] == "DRAFT" and material["validation_status"] == "REJECTED"
    assert material["content"]["report"]["approval_status"] == "UNAPPROVED"
    assert material["content"]["report"]["results"][0]["status"] == "REJECTED"


def test_pagination_and_empty_library(student_client):
    assert student_client.get("/materials").json() == {"items": [], "total": 0, "offset": 0, "limit": 20}
    for i in range(3):
        assert student_client.post("/materials", json=material_payload(title=f"Test {i}")).status_code == 201
    page = student_client.get("/materials?offset=1&limit=1").json()
    assert len(page["items"]) == 1 and page["total"] == 3 and page["offset"] == 1

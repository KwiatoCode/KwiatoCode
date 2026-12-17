from copy import deepcopy
from uuid import UUID, uuid4
from sqlalchemy.orm import Session
from app.db.models import GeneratedArtifact
from approval_samples import confirmation
from material_samples import material_payload


def test_approval_commits_exact_snapshot_once_and_is_readable(student_client, db_engine):
    body = material_payload()
    before = student_client.post("/materials", json=body).json()
    payload = confirmation(before)
    path = f"/materials/{before['id']}/approve"
    response = student_client.post(path, json=payload)
    assert response.status_code == 200 and response.headers["cache-control"] == "no-store"
    after = response.json()
    assert after["status"] == "READY" and after["validation_status"] == "VERIFIED"
    receipt = after["content"]["approval"]
    assert receipt["status"] == "APPROVED" and receipt["reviewer"] == "LOCAL_TUTOR"
    assert receipt["content_hash"] == payload["expected_hash"]
    assert receipt["approved_at"].endswith("Z")
    for key in ("worksheet", "report"):
        assert after["content"][key] == before["content"][key]
    for key in ("id", "title", "created_at"):
        assert after[key] == before[key]
    assert student_client.post(path, json=payload).json() == after
    assert student_client.get(f"/materials/{after['id']}").json() == after
    page = student_client.get("/materials").json()
    assert page["total"] == 1 and page["items"][0]["status"] == "READY"
    assert "owner_id" not in after and "approved_by_id" not in receipt
    with Session(db_engine) as session:
        row = session.get(GeneratedArtifact, UUID(after["id"]))
        assert row.status == "READY" and row.content == after["content"]
    # Retrying the original save may return the now-approved record, never demote it.
    assert student_client.post("/materials", json=body).json() == after


def test_copy_of_approved_material_needs_its_own_decision(student_client):
    body = material_payload()
    original = student_client.post("/materials", json=body).json()
    ready = student_client.post(f"/materials/{original['id']}/approve", json=confirmation(original)).json()
    copy_body = deepcopy(body)
    copy_body.update(request_id=str(uuid4()), title="Osobna kopia po przeglądzie")
    copy = student_client.post("/materials", json=copy_body).json()
    assert copy["status"] == "DRAFT" and copy["content"]["approval"] is None
    assert student_client.get(f"/materials/{ready['id']}").json() == ready
    assert student_client.post(f"/materials/{copy['id']}/approve", json=confirmation(original)).status_code == 409

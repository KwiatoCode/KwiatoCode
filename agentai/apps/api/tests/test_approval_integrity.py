from copy import deepcopy
from uuid import UUID, uuid4
import pytest
from sqlalchemy.orm import Session
from app.db.models import GeneratedArtifact
from approval_samples import confirmation
from material_samples import material_payload


@pytest.mark.parametrize("change", ["title", "worksheet", "hash", "time", "missing", "draft", "reviewer"])
def test_receipt_never_survives_a_changed_snapshot(student_client, db_engine, change):
    saved = student_client.post("/materials", json=material_payload()).json()
    approved = student_client.post(f"/materials/{saved['id']}/approve", json=confirmation(saved)).json()
    with Session(db_engine) as session:
        row = session.get(GeneratedArtifact, UUID(saved["id"]))
        content = deepcopy(row.content)
        if change == "title":
            row.title = "Inny tytuł"
        if change == "worksheet":
            content["worksheet"]["questions"][0]["answer"] = "x = 999"
        if change == "hash":
            content["approval"]["content_hash"] = "0" * 64
        if change == "time":
            content["approval"]["approved_at"] = "2026-01-01T12:00:00"
        if change == "missing":
            content.pop("approval")
        if change == "draft":
            row.status = "DRAFT"
        if change == "reviewer":
            content["approval"]["reviewer"] = "UNVERIFIED_USER"
        row.content = content
        session.commit()
    assert student_client.get(f"/materials/{saved['id']}").status_code == 503
    assert student_client.get("/materials").status_code == 503
    assert student_client.post(f"/materials/{saved['id']}/approve", json=confirmation(approved)).status_code == 503


def test_legacy_draft_without_receipt_still_reads_without_mutating_database(student_client, db_engine):
    saved = student_client.post("/materials", json=material_payload()).json()
    with Session(db_engine) as session:
        row = session.get(GeneratedArtifact, UUID(saved["id"]))
        content = deepcopy(row.content)
        content.pop("approval")
        row.content = content
        session.commit()
    assert student_client.get(f"/materials/{saved['id']}").json() == saved
    with Session(db_engine) as session:
        assert "approval" not in session.get(GeneratedArtifact, UUID(saved["id"])).content


def test_foreign_record_is_neither_read_nor_approved(student_client, db_engine):
    from app.db.models import User
    saved = student_client.post("/materials", json=material_payload()).json()
    with Session(db_engine) as session:
        other = User(id=uuid4(), display_name="TEST owner", is_active=True)
        session.add(other)
        session.flush()
        row = session.get(GeneratedArtifact, UUID(saved["id"]))
        row.owner_id = other.id
        session.commit()
    assert student_client.post(f"/materials/{saved['id']}/approve", json=confirmation(saved)).status_code == 404

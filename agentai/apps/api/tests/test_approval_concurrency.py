from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import UUID
from sqlalchemy.orm import Session
from app.local_access import LOCAL_OWNER_ID
from app.materials.approval_models import ApprovalRequest
from app.materials.approving import approve_material
from app.db.models import GeneratedArtifact
from approval_samples import confirmation
from material_samples import material_payload


def test_concurrent_confirmations_preserve_one_decision(student_client, db_engine):
    saved = student_client.post("/materials", json=material_payload()).json()
    payload = ApprovalRequest.model_validate(confirmation(saved))
    barrier = Barrier(2)
    def action():
        with Session(db_engine) as session:
            barrier.wait(timeout=5)
            return approve_material(session, LOCAL_OWNER_ID, UUID(saved["id"]), payload).model_dump(mode="json")
    with ThreadPoolExecutor(max_workers=2) as pool:
        a, b = list(pool.map(lambda _: action(), range(2)))
    assert a == b and a["status"] == "READY"
    assert student_client.get("/materials").json()["total"] == 1


def test_compare_and_swap_handles_a_lost_race(student_client, db_engine, monkeypatch):
    from app.materials import approving
    saved = student_client.post("/materials", json=material_payload()).json()
    payload = ApprovalRequest.model_validate(confirmation(saved))
    original_read = approving.read_row
    committed = []
    def race(row):
        result = original_read(row)
        # Simulate another process completing after our read, before our UPDATE.
        if not committed:
            committed.append(True)
            with Session(db_engine) as other:
                ready = approve_material(other, LOCAL_OWNER_ID, UUID(saved["id"]), payload)
                committed.append(ready.model_dump(mode="json"))
        return result
    monkeypatch.setattr(approving, "read_row", race)
    with Session(db_engine) as session:
        result = approve_material(session, LOCAL_OWNER_ID, UUID(saved["id"]), payload)
    assert result.model_dump(mode="json") == committed[1]
    with Session(db_engine) as session:
        assert session.get(GeneratedArtifact, UUID(saved["id"])).status == "READY"

from uuid import uuid4
import pytest
from approval_samples import confirmation
from material_samples import material_payload


@pytest.mark.parametrize("change", [{}, {"confirmed": False}, {"confirmed": 1}, {"confirmed": "true"},
    {"expected_hash": "0" * 64}, {"expected_hash": "broken"}, {"status": "READY"},
    {"approval": {}}, {"report": {}}, {"owner_id": str(uuid4())}, {"approved_at": "2026-01-01"}])
def test_missing_forged_or_stale_confirmation_is_not_approval(student_client, change):
    saved = student_client.post("/materials", json=material_payload()).json()
    payload = {**confirmation(saved), **change} if change else {}
    code = student_client.post(f"/materials/{saved['id']}/approve", json=payload).status_code
    assert code == (409 if change.get("expected_hash") == "0" * 64 else 422)
    assert student_client.get(f"/materials/{saved['id']}").json() == saved


@pytest.mark.parametrize("answer,expected", [("x = 999", "REJECTED"), ("Rozwiązaniem jest dziesięć", "REQUIRES_REVIEW")])
def test_bad_or_unsupported_answer_cannot_be_approved(student_client, answer, expected):
    body = material_payload()
    body["worksheet"]["questions"][0]["answer"] = answer
    saved = student_client.post("/materials", json=body).json()
    assert saved["validation_status"] == expected
    response = student_client.post(f"/materials/{saved['id']}/approve", json=confirmation(saved))
    assert response.status_code == 409
    assert student_client.get(f"/materials/{saved['id']}").json() == saved


def test_confirmation_needs_token_and_an_existing_owned_record(student_client):
    saved = student_client.post("/materials", json=material_payload()).json()
    payload = confirmation(saved)
    assert student_client.post(f"/materials/{saved['id']}/approve", json=payload,
        headers={"X-AgentAI-Internal": "wrong"}).status_code == 403
    assert student_client.post(f"/materials/{uuid4()}/approve", json=payload).status_code == 404
    assert student_client.post("/materials/not-an-id/approve", json=payload).status_code == 422
    assert student_client.get(f"/materials/{saved['id']}/approve").status_code == 405

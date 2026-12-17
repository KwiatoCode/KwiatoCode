from uuid import uuid4

import pytest
from material_samples import material_payload


@pytest.mark.parametrize("field,value", [
    ("answer", ""), ("solution_steps", [""]), ("solution_steps", []),
    ("solution_steps", ["Krok"] * 6), ("answer", "x" * 81),
])
def test_invalid_edit_does_not_create_a_partial_copy(student_client, field, value):
    body = material_payload()
    body["worksheet"]["questions"][0][field] = value
    assert student_client.post("/materials", json=body).status_code == 422
    assert student_client.get("/materials").json()["total"] == 0


def test_corrected_copy_is_verified_without_overwriting_rejected_source(student_client):
    body = material_payload()
    correct = body["worksheet"]["questions"][0]["answer"]
    body["worksheet"]["questions"][0]["answer"] = "x = 999"
    rejected = student_client.post("/materials", json=body).json()
    body["request_id"] = str(uuid4())
    body["worksheet"]["questions"][0]["answer"] = correct
    response = student_client.post("/materials", json=body)
    assert response.status_code == 201 and response.json()["validation_status"] == "VERIFIED"
    assert response.json()["content"]["report"]["approval_status"] == "UNAPPROVED"
    assert student_client.get(f"/materials/{rejected['id']}").json() == rejected


def test_wrong_step_is_not_hidden_by_correct_final_answer(student_client):
    body = material_payload()
    body["worksheet"]["questions"][0]["solution_steps"][1] = "3x = 33 - 3 = 40"
    response = student_client.post("/materials", json=body)
    assert response.status_code == 201 and response.json()["validation_status"] == "REJECTED"

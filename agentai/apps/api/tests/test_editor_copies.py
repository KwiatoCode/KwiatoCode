"""Existing save endpoint must preserve the source and recompute edited copies."""
from copy import deepcopy
from uuid import uuid4

from material_samples import material_payload


def test_edited_copy_preserves_original_and_has_fresh_rejected_report(student_client):
    body = material_payload()
    original = student_client.post("/materials", json=body).json()
    copy = deepcopy(body)
    copy.update(request_id=str(uuid4()), title="Kopia — żółta karta")
    copy["worksheet"]["questions"][0]["answer"] = "x = 999"
    edited = student_client.post("/materials", json=copy)
    assert edited.status_code == 201
    result = edited.json()
    assert result["validation_status"] == "REJECTED" and result["status"] == "DRAFT"
    assert result["content"]["report"]["approval_status"] == "UNAPPROVED"
    assert result["content"]["report"]["worksheet_hash"] != original["content"]["report"]["worksheet_hash"]
    assert student_client.get(f"/materials/{body['request_id']}").json() == original
    assert student_client.get(f"/materials/{copy['request_id']}").json() == result
    assert student_client.post("/materials", json=copy).json() == result
    assert student_client.get("/materials").json()["total"] == 2
    for method in ("patch", "put", "delete"):
        assert getattr(student_client, method)(f"/materials/{body['request_id']}").status_code == 405


def test_removed_and_replaced_question_can_be_saved_as_separate_copy(student_client):
    body = material_payload()
    original = student_client.post("/materials", json=body).json()
    copy = deepcopy(body)
    copy.update(request_id=str(uuid4()), title="Wymiana i usunięcie — kopia")
    w = copy["worksheet"]
    request = {**w["parameters"], "count": 10, "seed": 2028}
    batch = student_client.post("/generation/preview", json=request).json()
    used = {q["id"] for q in w["questions"]}
    candidate = next(q for q in batch["questions"] if q["id"] not in used)
    w["questions"][-1] = candidate
    del w["questions"][1]
    for i, q in enumerate(w["questions"], 1):
        q["number"] = i
    w["parameters"]["count"] = len(w["questions"])
    w["total_points"] = sum(q["points"] for q in w["questions"])
    w["estimated_minutes"] = sum(q["estimated_minutes"] for q in w["questions"])
    response = student_client.post("/materials", json=copy)
    assert response.status_code == 201
    result = response.json()
    assert result["validation_status"] == "VERIFIED" and result["question_count"] == 4
    assert result["content"]["worksheet"] == w
    assert student_client.get(f"/materials/{body['request_id']}").json() == original

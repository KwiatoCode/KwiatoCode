from uuid import UUID
import pytest
from sqlalchemy.orm import Session
from app.db.models import GeneratedArtifact
from material_samples import material_payload


@pytest.mark.parametrize("mutation", ["answer", "report", "schema", "status"])
def test_saved_data_mismatch_never_shows_success(student_client, db_engine, mutation):
    data = student_client.post("/materials", json=material_payload()).json()
    with Session(db_engine) as session:
        row = session.get(GeneratedArtifact, UUID(data["id"]))
        content = {**row.content}
        if mutation == "answer":
            content["worksheet"]["questions"][0]["answer"] = "x = 999"
        if mutation == "report":
            content["report"]["worksheet_hash"] = "0" * 64
        if mutation == "schema":
            content["schema_version"] = "unknown"
        if mutation == "status":
            row.status = "READY"
        # Assign a new JSON object so SQLAlchemy tracks the change.
        row.content = {}
        session.flush()
        row.content = content
        session.commit()
    assert student_client.get(f"/materials/{data['id']}").status_code == 503
    assert student_client.get("/materials").status_code == 503


def test_contract_comes_from_real_models():
    from tools.material_contract import render_types, render_schema
    import json
    result = render_types()
    assert 'status: "DRAFT"' in result
    assert "owner_id" not in result and "student_id" not in result
    schema = json.loads(render_schema())
    assert schema["properties"]["content"]["$ref"].endswith("MaterialContent")


def test_read_routes_do_not_expose_mutation_endpoints(student_client):
    data = student_client.post("/materials", json=material_payload()).json()
    for method in ["PATCH", "PUT", "DELETE"]:
        assert student_client.request(method, f"/materials/{data['id']}").status_code == 405

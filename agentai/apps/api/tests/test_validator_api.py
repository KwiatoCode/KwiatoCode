import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.validation.report import MathReport
from validation_samples import sample


@pytest.fixture
def client(tmp_path, monkeypatch):
    token = tmp_path / "validation-token"
    token.write_text("4" * 64)
    monkeypatch.setenv("AGENTAI_LOCAL_TUTOR_MODE", "1")
    monkeypatch.setenv("AGENTAI_INTERNAL_TOKEN_FILE", str(token))
    monkeypatch.delenv("AGENTAI_DB_PASSWORD_FILE", raising=False)
    with TestClient(app, base_url="http://127.0.0.1", headers={"X-AgentAI-Internal": "4" * 64}) as result:
        yield result


def test_validate_http_no_database_or_ai(client):
    body = {"worksheet": sample().model_dump()}
    response = client.post("/generation/validate", json=body)
    assert response.status_code == 200
    report = MathReport.model_validate(response.json())
    assert report.status == "VERIFIED" and report.approval_status == "UNAPPROVED"
    assert response.headers["cache-control"] == "no-store"
    assert response.headers["x-agentai-service"] == "agentai-api"
    assert response.json() == client.post("/generation/validate", json=body).json()
    body["worksheet"]["questions"][0]["answer"] = "x = 999"
    bad = client.post("/generation/validate", json=body)
    assert bad.status_code == 200 and bad.json()["status"] == "REJECTED"
    assert bad.json()["worksheet_hash"] != report.worksheet_hash


@pytest.mark.parametrize("change", ["schema", "status", "count", "extra", "coefficient", "oversize"])
def test_invalid_structure_fails_without_reflecting_input(client, change):
    body = {"worksheet": sample().model_dump()}
    if change == "schema":
        body["worksheet"]["schema_version"] = "new"
    if change == "status":
        body["worksheet"]["questions"][0]["validator_status"] = "VERIFIED"
    if change == "count":
        body["worksheet"]["questions"] *= 3
    if change == "extra":
        body["secret"] = "TEST_SECRET"
    if change == "coefficient":
        body["worksheet"]["questions"][0]["verification_spec"]["a"] = 0
    if change == "oversize":
        body["worksheet"]["questions"][0]["answer"] = "x" * 300
    response = client.post("/generation/validate", json=body)
    assert response.status_code == 422 and "TEST_SECRET" not in response.text


def test_access_gates_and_methods(client, monkeypatch):
    body = {"worksheet": sample().model_dump()}
    assert client.post("/generation/validate", json=body, headers={"X-AgentAI-Internal": "wrong"}).status_code == 403
    assert client.get("/generation/validate").status_code == 405
    monkeypatch.setenv("AGENTAI_LOCAL_TUTOR_MODE", "0")
    assert client.post("/generation/validate", json=body).status_code == 503

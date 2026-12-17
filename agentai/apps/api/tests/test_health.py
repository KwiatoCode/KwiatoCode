import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.main import app
from app.schemas import HealthResponse


def test_health_contract() -> None:
    with TestClient(app, base_url="http://127.0.0.1") as client:
        response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
    assert response.headers["x-agentai-service"] == "agentai-api"
    assert response.headers["cache-control"] == "no-store"


@pytest.mark.parametrize("method,path,code", [
    ("GET", "/missing", 404), ("POST", "/health", 405),
])
def test_no_unimplemented_endpoints(method: str, path: str, code: int) -> None:
    with TestClient(app, base_url="http://localhost") as client:
        assert client.request(method, path).status_code == code


def test_untrusted_host_is_rejected() -> None:
    with TestClient(app, base_url="http://untrusted.example") as client:
        assert client.get("/health").status_code == 400


def test_no_wildcard_cors() -> None:
    with TestClient(app, base_url="http://127.0.0.1") as client:
        response = client.get("/health", headers={"Origin": "https://untrusted.example"})
    assert "access-control-allow-origin" not in response.headers


def test_openapi_and_docs() -> None:
    with TestClient(app, base_url="http://127.0.0.1") as client:
        schema = client.get("/openapi.json").json()
        assert client.get("/docs").status_code == 200
    assert set(schema["paths"]) == {
        "/cke-work/teacher/students", "/cke-work/teacher/assignments",
        "/cke-work/teacher/assignments/{ident}", "/cke-work/teacher/assignments/{ident}/grade",
        "/cke-work/teacher/students/{student}/progress", "/cke-work/learner/assignments",
        "/cke-work/learner/progress", "/cke-work/learner/assignments/{ident}",
        "/cke-work/learner/assignments/{ident}/actions", "/cke-work/learner/assignments/{ident}/pages/{task_id}/{page}",
        "/cke-bank/catalog", "/cke-bank/tasks", "/cke-bank/tasks/{ident}",
        "/cke-bank/files/{digest}", "/cke-bank/pages/{digest}/{page}",
        "/cke-bank/sets", "/cke-bank/sets/{ident}", "/cke-bank/sets/{ident}/approve",
        "/cke-bank/sets/{ident}/edition/{audience}","/generation/exam-catalogue", "/generation/catalogue", "/tutoring/catalog", "/tutoring/students/{student_id}", "/learning/home", "/learning/sessions", "/learning/sessions/{ident}", "/learning/sessions/{ident}/actions", "/auth/login", "/auth/logout", "/auth/me", "/auth/password", "/learner/home", "/cke/sources", "/cke/sources/{source_id}", "/study-plans/{plan_id}/progress", "/study-plans", "/students/{student_id}/progress", "/assessments", "/assessments/{assessment_id}", "/ai/live/trials/{call_id}/material", "/ai/live/status", "/ai/live/trial", "/ai/status", "/health", "/ready", "/students", "/generation/preview", "/generation/validate", "/materials", "/materials/{material_id}", "/materials/{material_id}/approve",
        "/materials/{material_id}/editions/student", "/materials/{material_id}/editions/teacher"}
    prop = schema["components"]["schemas"]["HealthResponse"]["properties"]["status"]
    assert prop["const"] == "ok"


@pytest.mark.parametrize("value", [{"status": "failed"}, {"status": 1},
                                    {"status": "ok", "secret": "unexpected"}, {}])
def test_strict_response_model(value: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        HealthResponse.model_validate(value)

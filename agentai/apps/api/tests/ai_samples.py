import json

from fastapi.testclient import TestClient

from app.main import app


def policy():
    return {"schema_version": "ai-policy-v1", "planned_provider": "openai", "planned_model": None,
            "allow_paid_calls": False, "currency": "PLN", "operation_limit_grosz": 0,
            "day_limit_grosz": 0, "month_limit_grosz": 0, "max_output_tokens": 2048,
            "timeout_seconds": 45, "max_retries": 0}


def configure(tmp_path, monkeypatch, data=None):
    file = tmp_path / "ai-policy.json"
    file.write_text(json.dumps(policy() if data is None else data), encoding="utf-8")
    monkeypatch.setenv("AGENTAI_AI_POLICY_FILE", str(file))
    token = tmp_path / "token"
    token.write_text("9" * 64)
    monkeypatch.setenv("AGENTAI_LOCAL_TUTOR_MODE", "1")
    monkeypatch.setenv("AGENTAI_INTERNAL_TOKEN_FILE", str(token))
    return file


def client():
    return TestClient(app, base_url="http://127.0.0.1", headers={"X-AgentAI-Internal": "9" * 64})


def request():
    return {"topic": "LINEAR_EQUATIONS", "kind": "WORKSHEET", "difficulty": "P1",
            "count": 5, "duration_minutes": 15, "seed": 2027}

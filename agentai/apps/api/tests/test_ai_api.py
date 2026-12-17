import socket
import pytest
from app.ai.models import AIStatus
from app.ai.providers import ProviderUnavailable, get_provider
from app.generation.schemas import GenerationRequest
from app.generation.service import generate_preview
from ai_samples import client, configure, request


def test_read_config_with_network_blocked(tmp_path, monkeypatch):
    configure(tmp_path, monkeypatch)
    def blocked(*args, **kwargs):
        raise AssertionError("Network is forbidden")
    monkeypatch.setattr(socket, "create_connection", blocked)
    with client() as api:
        result = api.get("/ai/status")
        assert result.status_code == 200
        assert result.headers["cache-control"] == "no-store"
        assert result.headers["x-agentai-service"] == "agentai-api"
        assert AIStatus.model_validate(result.json()).remote_calls_enabled is False
        assert api.get("/ai/status", headers={"X-AgentAI-Internal": "bad"}).status_code == 403
        assert api.get("/ai/status?model=SECRET").status_code == 400
        assert api.post("/ai/status", json={"allow_paid_calls": True}).status_code == 405
        monkeypatch.setenv("AGENTAI_LOCAL_TUTOR_MODE", "0")
        assert api.get("/ai/status").status_code == 503


def test_bad_config_does_not_break_templates(tmp_path, monkeypatch):
    file = configure(tmp_path, monkeypatch)
    file.write_text('{"api_key":"SECRET"}')
    with client() as api:
        result = api.get("/ai/status")
        assert result.status_code == 503 and "SECRET" not in result.text
        result = api.post("/generation/preview", json=request())
        assert result.status_code == 200
        assert result.json() == generate_preview(GenerationRequest(**request())).model_dump(mode="json")


@pytest.mark.parametrize("name", ["openai", "OPENAI", "", "other"])
def test_no_silent_fallback(name):
    with pytest.raises(ProviderUnavailable):
        get_provider(name)


@pytest.mark.parametrize("difficulty", ["P0", "P1"])
def test_templates_unchanged(difficulty):
    for seed in range(50):
        data = GenerationRequest(**{**request(), "difficulty": difficulty, "seed": seed})
        assert get_provider("mock").generate(data) == generate_preview(data)

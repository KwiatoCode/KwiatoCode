from app.ai.models import AIStatus
from tools.ai_contract import render_schema, render_types
from ai_samples import policy


def test_contract_contains_no_secret():
    expected = {"schema_version", "stage", "active_provider", "integration_status",
                "remote_calls_enabled", "settings"}
    assert set(AIStatus.model_json_schema()["properties"]) == expected
    assert "api_key" not in render_schema() and "api_key" not in render_types()
    assert "remote_calls_enabled: false" in render_types()
    assert 'active_provider: "mock"' in render_types()


def test_example_cannot_enable_payment():
    result = AIStatus(schema_version="ai-status-v1", stage="12a", active_provider="mock",
                      integration_status="CONFIG_ONLY", remote_calls_enabled=False, settings=policy())
    assert result.settings.allow_paid_calls is False

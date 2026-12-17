import json
import pytest
from pydantic import ValidationError
from app.ai.config import AIConfigurationError, current_status, read_policy
from app.ai.models import AIPolicy
from ai_samples import configure, policy


@pytest.mark.parametrize("changes", [
    {"allow_paid_calls": True}, {"allow_paid_calls": 0}, {"allow_paid_calls": "false"},
    {"max_retries": False}, {"max_retries": 1}, {"max_retries": "0"},
    {"operation_limit_grosz": -1}, {"operation_limit_grosz": True},
    {"day_limit_grosz": 5}, {"month_limit_grosz": 10000001},
    {"planned_model": "sk-secret"}, {"planned_model": ""}, {"planned_model": "unsafe\nmodel"},
    {"planned_model": "x" * 101}, {"planned_provider": "arbitrary"},
    {"max_output_tokens": 9000}, {"timeout_seconds": 121},
    {"api_key": "secret"}, {"currency": "USD"}, {"schema_version": "future"},
])
def test_reject_unsafe_policy(changes):
    with pytest.raises(ValidationError):
        AIPolicy.model_validate({**policy(), **changes})


def test_status_reads_real_file_without_enabling_network(tmp_path, monkeypatch):
    data = {**policy(), "planned_model": "example-model", "operation_limit_grosz": 10,
            "day_limit_grosz": 100, "month_limit_grosz": 500}
    file = configure(tmp_path, monkeypatch, data)
    monkeypatch.setenv("OPENAI_API_KEY", "not-used")
    monkeypatch.setenv("AI_PROVIDER", "openai")
    status = current_status()
    assert status.settings.planned_model == "example-model"
    assert status.active_provider == "mock" and status.remote_calls_enabled is False
    data["month_limit_grosz"] = 600
    file.write_text(json.dumps(data))
    assert read_policy().month_limit_grosz == 600


@pytest.mark.parametrize("raw", [b"", b"{}", b"null", b"[]", b"x" * 8193,
                                   b"\xff", b'{"api_key":"SECRET"}', b'{"a":1,"a":2}'])
def test_broken_files_fail_without_leaks(tmp_path, monkeypatch, raw):
    file = configure(tmp_path, monkeypatch)
    file.write_bytes(raw)
    with pytest.raises(AIConfigurationError) as error:
        current_status()
    assert "SECRET" not in str(error.value) and str(tmp_path) not in str(error.value)


def test_utf8_bom_and_missing_file(tmp_path, monkeypatch):
    file = configure(tmp_path, monkeypatch)
    file.write_bytes(b"\xef\xbb\xbf" + file.read_bytes())
    assert read_policy().currency == "PLN"
    file.unlink()
    with pytest.raises(AIConfigurationError):
        read_policy()

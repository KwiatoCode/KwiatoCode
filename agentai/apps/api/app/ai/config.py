"""Read only a bounded, non-secret JSON policy. Never query a provider."""
import json
import os
from pathlib import Path

from pydantic import ValidationError

from app.ai.models import AIPolicy, AIStatus


class AIConfigurationError(Exception):
    pass


def unique_keys(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key")
        result[key] = value
    return result


def read_policy() -> AIPolicy:
    path = os.environ.get("AGENTAI_AI_POLICY_FILE", "/run/agentai-settings/ai-policy.json")
    try:
        with Path(path).open("rb") as source:
            raw = source.read(8193)
        if len(raw) > 8192:
            raise ValueError("Policy is too large")
        data = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique_keys)
        if not isinstance(data, dict):
            raise ValueError("Policy must be an object")
        # Literal[False]/Literal[0] alone can compare equal to 0/False in Python.
        if type(data.get("allow_paid_calls")) is not bool:
            raise ValueError("Paid flag must be a boolean")
        if type(data.get("max_retries")) is not int:
            raise ValueError("Retries must be an integer")
        return AIPolicy.model_validate(data)
    except (OSError, UnicodeError, ValueError, ValidationError, RecursionError):
        raise AIConfigurationError("Nieprawidłowa lub brakująca konfiguracja AI.") from None


def current_status() -> AIStatus:
    return AIStatus(schema_version="ai-status-v1", stage="12a", active_provider="mock",
                    integration_status="CONFIG_ONLY", remote_calls_enabled=False,
                    settings=read_policy())

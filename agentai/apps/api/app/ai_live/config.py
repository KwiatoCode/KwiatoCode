import json
import os
import re
from hashlib import sha256
from pathlib import Path
from typing import Literal, Self
from pydantic import BaseModel, ConfigDict, Field, model_validator
from fastapi import HTTPException
from app.ai.config import unique_keys

class LivePolicy(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    schema_version: Literal['ai-live-policy-v1'] = 'ai-live-policy-v1'
    enabled: bool = False
    model: str | None = Field(default=None, max_length=100, pattern='^[a-z0-9][a-z0-9._:-]*$')
    input_grosz_per_million: int = Field(default=0, ge=0, le=1000000)
    output_grosz_per_million: int = Field(default=0, ge=0, le=1000000)
    operation_limit_grosz: int = Field(default=0, ge=0, le=1000)
    day_limit_grosz: int = Field(default=0, ge=0, le=10000)
    month_limit_grosz: int = Field(default=0, ge=0, le=100000)
    max_output_tokens: int = Field(default=512, ge=256, le=2048)
    timeout_seconds: int = Field(default=40, ge=5, le=60)

    @model_validator(mode='after')
    def coherent(self) -> Self:
        if self.model and self.model.startswith('sk-'):
            raise ValueError('Model is not a credential')
        if not self.operation_limit_grosz <= self.day_limit_grosz <= self.month_limit_grosz:
            raise ValueError('Invalid limits')
        if self.enabled and (not self.model or min(self.input_grosz_per_million, self.output_grosz_per_million, self.operation_limit_grosz) <= 0):
            raise ValueError('Enabling requires model, rates and positive budgets')
        return self

    def digest(self) -> str:
        return sha256(self.model_dump_json().encode()).hexdigest()

    def price(self, inputs: int, outputs: int) -> int:
        return (inputs * self.input_grosz_per_million + outputs * self.output_grosz_per_million + 999999) // 1000000

    def reserve(self) -> int:
        return max(1, self.price(16384, self.max_output_tokens))

def read_live_policy() -> LivePolicy:
    try:
        path = os.environ.get('AGENTAI_AI_LIVE_FILE', '/run/agentai-settings/ai-live.json')
        with Path(path).open('rb') as f:
            raw = f.read(8193)
        if len(raw) > 8192:
            raise ValueError('Too large')
        return LivePolicy.model_validate(json.loads(raw.decode('utf-8-sig'), object_pairs_hook=unique_keys))
    except (OSError, UnicodeError, ValueError, RecursionError):
        raise HTTPException(503, 'Nieprawidłowy plik ai-live.json; szablony pozostają dostępne.') from None

def read_key() -> str:
    try:
        with Path(os.environ.get('AGENTAI_OPENAI_KEY_FILE', '/run/agentai-live-secrets/openai-key.txt')).open('rb') as f:
            key = f.read(1025).decode('ascii').strip()
        if not re.fullmatch('sk-[A-Za-z0-9_-]{16,1000}', key):
            raise ValueError('Invalid key')
        return key
    except (OSError, UnicodeError, ValueError):
        raise HTTPException(503, 'Brak poprawnego klucza. Użyj dev.ps1 ai-setup; nie wklejaj klucza do czatu.') from None

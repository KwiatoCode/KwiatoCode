from datetime import datetime
from typing import Literal
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field, field_validator
from app.ai_live.config import LivePolicy

class StrictModel(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)

class TrialRequest(StrictModel):
    request_id: UUID = Field(strict=False)
    difficulty: Literal['P0', 'P1']
    policy_hash: str = Field(pattern='^[a-f0-9]{64}$')
    confirm_paid: bool

    @field_validator('confirm_paid')
    @classmethod
    def consent(cls, value: bool) -> bool:
        if value is not True:
            raise ValueError('Explicit consent required')
        return value

class Equation(StrictModel):
    a: int = Field(ge=-9, le=9)
    b: int = Field(ge=-9, le=9)
    c: int = Field(ge=-99, le=99)
    answer_numerator: int = Field(ge=-10000, le=10000)
    answer_denominator: int = Field(ge=1, le=10000)

class TrialResult(StrictModel):
    statement: str
    model_answer: str
    calculated_answer: str
    math_status: Literal['VERIFIED', 'REJECTED']
    checks: list[str]
    scope: Literal['COEFFICIENTS_AND_ANSWER_ONLY'] = 'COEFFICIENTS_AND_ANSWER_ONLY'

class CallView(StrictModel):
    request_id: UUID
    model: str
    difficulty: Literal['P0', 'P1']
    state: Literal['PENDING', 'COMPLETE', 'FAILED', 'UNKNOWN', 'OVERRUN']
    created_at: datetime
    reserved_grosz: int
    counted_grosz: int
    input_tokens: int | None
    output_tokens: int | None
    error_code: str | None
    result: TrialResult | None

class LiveStatus(StrictModel):
    schema_version: Literal['ai-live-status-v1'] = 'ai-live-status-v1'
    stage: Literal['12b'] = '12b'
    settings: LivePolicy
    policy_hash: str
    key_present: bool
    ready_for_trial: bool
    reason: str
    reservation_grosz: int
    day_counted_grosz: int
    month_counted_grosz: int
    unresolved_grosz: int
    calls: list[CallView]

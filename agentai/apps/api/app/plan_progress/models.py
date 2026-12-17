from datetime import datetime
from typing import Literal
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field, field_validator

SessionStatus = Literal['PLANNED', 'DONE', 'SKIPPED']

class SessionChange(BaseModel):
    model_config = ConfigDict(extra='forbid')
    request_id: UUID
    session_number: int = Field(ge=1, le=12, strict=True)
    expected_revision: int = Field(ge=0, le=2147483646, strict=True)
    status: SessionStatus
    confirmed: Literal[True]

    @field_validator('confirmed', mode='before')
    @classmethod
    def explicit_action(cls, value: object) -> bool:
        if value is not True:
            raise ValueError('Potwierdź zmianę statusu sesji.')
        return True

class SessionState(BaseModel):
    model_config = ConfigDict(extra='forbid')
    number: int = Field(ge=1, le=12, strict=True)
    status: SessionStatus
    revision: int = Field(ge=0, le=2147483647, strict=True)
    marked_at: datetime | None

class PlanProgress(BaseModel):
    model_config = ConfigDict(extra='forbid')
    schema_version: Literal['plan-progress-v1']
    plan_id: UUID
    student_id: UUID
    revision: int = Field(ge=0, le=2147483647, strict=True)
    sessions: list[SessionState] = Field(min_length=3, max_length=12)

class ChangeReceipt(BaseModel):
    model_config = ConfigDict(extra='forbid')
    request_id: UUID
    session_number: int = Field(ge=1, le=12, strict=True)
    status: SessionStatus
    revision: int = Field(ge=1, le=2147483647, strict=True)
    recorded_at: datetime
    progress: PlanProgress

from datetime import date
import re
from typing import Literal
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field, field_validator

class PlanParameters(BaseModel):
    model_config = ConfigDict(extra='forbid')
    start_date: date
    weeks: int = Field(ge=1, le=4, strict=True)
    minutes_per_week: int = Field(ge=15, le=180, strict=True)

    @field_validator('start_date', mode='before')
    @classmethod
    def calendar_date(cls, value: object) -> date:
        if isinstance(value, str) and re.fullmatch(r'20[0-9]{2}-[0-9]{2}-[0-9]{2}', value):
            return date.fromisoformat(value)
        if isinstance(value, date) and type(value) is date and 2000 <= value.year <= 2099:
            return value
        raise ValueError('Wpisz datę YYYY-MM-DD z lat 2000–2099.')

class PlanCreate(PlanParameters):
    request_id: UUID
    student_id: UUID
    confirmed: Literal[True]

    @field_validator('confirmed', mode='before')
    @classmethod
    def explicit_consent(cls, value: object) -> bool:
        if value is not True:
            raise ValueError('Potwierdź utworzenie propozycji planu.')
        return True

import unicodedata
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class StudentFields(BaseModel):
    model_config = ConfigDict(extra="forbid", from_attributes=True)
    pseudonym: str = Field(min_length=1, max_length=80)
    exam_year: int = Field(ge=2000, le=2200, strict=True)
    target_percent: int = Field(ge=0, le=100, strict=True)
    lessons_per_week: int = Field(ge=0, le=14, strict=True)
    study_minutes_per_week: int = Field(ge=0, le=10080, strict=True)

    @field_validator("pseudonym", mode="before")
    @classmethod
    def clean_pseudonym(cls, value: object) -> str:
        if not isinstance(value, str):
            raise ValueError("Pseudonim musi być tekstem.")
        value = unicodedata.normalize("NFC", value).strip()
        if any(unicodedata.category(char).startswith("C") or char in "<>" for char in value):
            raise ValueError("Użyj zwykłego tekstu bez znaczników i znaków sterujących.")
        return value


class StudentCreate(StudentFields):
    # Client-generated id for a retriable write, never an owner identity.
    request_id: UUID


class StudentRead(StudentFields):
    id: UUID
    created_at: datetime


class StudentPage(BaseModel):
    model_config = ConfigDict(extra="forbid")
    items: list[StudentRead]
    total: int = Field(ge=0)
    offset: int = Field(ge=0)
    limit: int = Field(ge=1, le=50)

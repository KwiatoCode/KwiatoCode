from typing import Literal, Self
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
Help = Literal['UNKNOWN', 'INDEPENDENT', 'HINT', 'GUIDED']
ErrorKind = Literal['UNKNOWN', 'KNOWLEDGE', 'CALCULATION', 'INTERPRETATION', 'METHOD', 'INATTENTION', 'TIME']

class StudentAnswer(BaseModel):
    model_config = ConfigDict(extra='forbid')
    question_id: str = Field(min_length=1, max_length=300)
    answer: str = Field(max_length=300, strict=True)
    assistance: Help
    seconds: int | None = Field(ge=0, le=86400, strict=True)
    error_kind: ErrorKind

    @field_validator('answer')
    @classmethod
    def no_controls(cls, value: str) -> str:
        if any((ord(c) < 32 or ord(c) == 127 for c in value)):
            raise ValueError('Wpisz odpowiedź w jednym wierszu.')
        return value.strip()

class AssessmentCreate(BaseModel):
    model_config = ConfigDict(extra='forbid')
    request_id: UUID
    material_id: UUID
    student_id: UUID
    expected_hash: str = Field(pattern='^[a-f0-9]{64}$')
    confirmed: Literal[True]
    answers: list[StudentAnswer] = Field(min_length=1, max_length=30)

    @field_validator('confirmed', mode='before')
    @classmethod
    def explicit_confirmation(cls, value: object) -> bool:
        if value is not True:
            raise ValueError('Potwierdź zapis odpowiedzi ucznia.')
        return True

    @model_validator(mode='after')
    def unique_questions(self) -> Self:
        ids = [row.question_id for row in self.answers]
        if len(set(ids)) != len(ids):
            raise ValueError('Powtórzone zadanie w ocenie.')
        return self

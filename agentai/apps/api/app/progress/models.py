from datetime import datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator
from app.generation.catalogue import SKILLS as CATALOGUE_SKILLS
from app.generation.exam_catalogue import EXAM_SKILLS
from app.assessments.models import AssessmentRead
from app.students.schemas import StudentRead

SkillId = Literal['linear-equations.one-step', 'linear-equations.two-step']

class ProgressSkill(BaseModel):
    model_config = ConfigDict(extra='forbid')
    skill_id: str = Field(pattern=r"^(linear-equations\.(one-step|two-step)|(catalog|exam)\.[a-z][a-z0-9_-]{0,79})$")

    @field_validator("skill_id")
    @classmethod
    def supported_skill(cls, value: str) -> str:
        if value.startswith("catalog.") and value.removeprefix("catalog.") not in CATALOGUE_SKILLS:
            raise ValueError("Unknown catalogue skill")
        if value.startswith("exam.") and value.removeprefix("exam.") not in EXAM_SKILLS:
            raise ValueError("Unknown exam skill")
        return value
    total: int = Field(ge=0, le=1500, strict=True)
    correct: int = Field(ge=0, le=1500, strict=True)
    incorrect: int = Field(ge=0, le=1500, strict=True)
    unanswered: int = Field(ge=0, le=1500, strict=True)
    unrecognized: int = Field(ge=0, le=1500, strict=True)
    independent_correct: int = Field(ge=0, le=1500, strict=True)
    independent: int = Field(ge=0, le=1500, strict=True)
    hinted: int = Field(ge=0, le=1500, strict=True)
    guided: int = Field(ge=0, le=1500, strict=True)
    assistance_unknown: int = Field(ge=0, le=1500, strict=True)
    timed: int = Field(ge=0, le=1500, strict=True)
    seconds_total: int | None = Field(ge=0, le=129600000, strict=True)

class StudentProgress(BaseModel):
    model_config = ConfigDict(extra='forbid')
    schema_version: Literal['student-progress-v1']
    generated_at: datetime
    window_limit: Literal[50]
    has_older_records: bool = Field(strict=True)
    student: StudentRead
    assessments: list[AssessmentRead] = Field(max_length=50)
    skills: list[ProgressSkill] = Field(min_length=2, max_length=162)

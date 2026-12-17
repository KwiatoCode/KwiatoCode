from datetime import datetime
from typing import Literal
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field
from app.assessments.inputs import AssessmentCreate, StudentAnswer
from app.generation.schemas import Worksheet
Grade = Literal['CORRECT', 'INCORRECT', 'UNANSWERED', 'UNRECOGNIZED']

class GradedAnswer(StudentAnswer):
    number: int = Field(ge=1, le=30, strict=True)
    statement: str
    expected_answer: str
    skill_id: str
    grade: Grade

class SkillResult(BaseModel):
    model_config = ConfigDict(extra='forbid')
    skill_id: str
    total: int = Field(ge=1, le=30, strict=True)
    correct: int = Field(ge=0, le=30, strict=True)
    incorrect: int = Field(ge=0, le=30, strict=True)
    unanswered: int = Field(ge=0, le=30, strict=True)
    unrecognized: int = Field(ge=0, le=30, strict=True)
    independent_correct: int = Field(ge=0, le=30, strict=True)

class AnswerReport(BaseModel):
    model_config = ConfigDict(extra='forbid')
    evaluator_version: Literal['linear-answers-v1', 'curriculum-answers-v1', 'exam-answers-v1']
    items: list[GradedAnswer] = Field(min_length=1, max_length=30)
    skills: list[SkillResult] = Field(min_length=1, max_length=30)

class AssessmentStored(BaseModel):
    model_config = ConfigDict(extra='forbid')
    schema_version: Literal['assessment-v1']
    request: AssessmentCreate
    worksheet: Worksheet
    report: AnswerReport
    material_title: str
    student_pseudonym: str

class AssessmentRead(BaseModel):
    model_config = ConfigDict(extra='forbid')
    id: UUID
    material_id: UUID
    student_id: UUID
    created_at: datetime
    material_title: str
    student_pseudonym: str
    report: AnswerReport

class AssessmentPage(BaseModel):
    model_config = ConfigDict(extra='forbid')
    items: list[AssessmentRead] = Field(max_length=10)
    total: int = Field(ge=0, strict=True)
    offset: int = Field(ge=0, le=1000000, strict=True)
    limit: Literal[10]

from datetime import date, datetime
from typing import Literal
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field
from app.progress.models import ProgressSkill, SkillId
from app.study_plans.inputs import PlanCreate, PlanParameters
Activity = Literal['CHECK', 'PRACTICE', 'INDEPENDENCE', 'REVIEW']

class PlanBasis(BaseModel):
    model_config = ConfigDict(extra='forbid')
    captured_at: datetime
    assessment_ids: list[UUID] = Field(max_length=50)
    has_older_records: bool = Field(strict=True)
    oldest_at: datetime | None
    newest_at: datetime | None
    profile_minutes_per_week: int = Field(ge=0, le=10080, strict=True)
    skills: list[ProgressSkill] = Field(min_length=2, max_length=2)

class StudySession(BaseModel):
    model_config = ConfigDict(extra='forbid')
    number: int = Field(ge=1, le=12, strict=True)
    week: int = Field(ge=1, le=4, strict=True)
    date: date
    minutes: int = Field(ge=5, le=60, strict=True)
    skill_id: SkillId
    activity: Activity

class PlanContent(BaseModel):
    model_config = ConfigDict(extra='forbid')
    schema_version: Literal['study-plan-v1']
    algorithm_version: Literal['linear-review-v1']
    parameters: PlanParameters
    student_pseudonym: str = Field(min_length=1, max_length=80)
    basis: PlanBasis
    end_date: date
    sessions: list[StudySession] = Field(min_length=3, max_length=12)

class PlanStored(BaseModel):
    model_config = ConfigDict(extra='forbid')
    request: PlanCreate
    plan: PlanContent

class PlanRead(BaseModel):
    model_config = ConfigDict(extra='forbid')
    id: UUID
    student_id: UUID
    created_at: datetime
    content: PlanContent

class PlanPage(BaseModel):
    model_config = ConfigDict(extra='forbid')
    items: list[PlanRead] = Field(max_length=10)
    total: int = Field(ge=0, strict=True)
    offset: int = Field(ge=0, le=1000000, strict=True)
    limit: Literal[10]

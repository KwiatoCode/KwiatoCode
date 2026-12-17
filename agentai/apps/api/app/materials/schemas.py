from datetime import datetime
from typing import Literal
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field, field_validator
from app.generation.schemas import Worksheet
from app.materials.approval_models import ApprovalRecord
from app.students.schemas import StudentFields
from app.validation.models import Status
from app.validation.report import MathReport


class MaterialCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    request_id: UUID
    title: str = Field(min_length=1, max_length=150)
    worksheet: Worksheet

    @field_validator("title", mode="before")
    @classmethod
    def clean_title(cls, value: object) -> str:
        return StudentFields.clean_pseudonym(value)


class MaterialContent(BaseModel):
    model_config = ConfigDict(extra="forbid")
    schema_version: Literal["material-v1"]
    worksheet: Worksheet
    report: MathReport
    approval: ApprovalRecord | None = None


class MaterialSummary(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: UUID
    title: str = Field(min_length=1, max_length=150)
    status: Literal["DRAFT", "READY"]
    created_at: datetime
    validation_status: Status
    question_count: int = Field(ge=1, le=30, strict=True)


class MaterialRead(MaterialSummary):
    content: MaterialContent


class MaterialPage(BaseModel):
    model_config = ConfigDict(extra="forbid")
    items: list[MaterialSummary] = Field(max_length=20)
    total: int = Field(ge=0, strict=True)
    offset: int = Field(ge=0, le=1000000, strict=True)
    limit: int = Field(ge=1, le=20, strict=True)

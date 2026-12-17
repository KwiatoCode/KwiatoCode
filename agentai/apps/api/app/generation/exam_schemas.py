"""Original matura-style worksheet request and immutable stored format."""

from typing import Literal, Self
from pydantic import BaseModel, ConfigDict, Field, model_validator
from app.generation.exam_catalogue import EXAM_SKILLS
from app.questions.exam import ExamQuestion


class ExamGenerationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    topic: Literal["EXAM_MATHEMATICS"]
    kind: Literal["WORKSHEET"]
    difficulty: Literal["P0", "P1"]
    count: int = Field(ge=1, le=30, strict=True)
    duration_minutes: int = Field(ge=5, le=180, strict=True)
    seed: int = Field(ge=0, le=999999999, strict=True)
    skill_ids: list[str] = Field(min_length=1, max_length=120)

    @model_validator(mode="after")
    def supported_selection(self) -> Self:
        if len(set(self.skill_ids)) != len(self.skill_ids) or any(
            skill not in EXAM_SKILLS for skill in self.skill_ids
        ):
            raise ValueError("Select distinct supported exam topics")
        return self


class ExamWorksheet(BaseModel):
    model_config = ConfigDict(extra="forbid")
    schema_version: Literal["worksheet-v3"]
    template_version: Literal["exam-v1"]
    provider: Literal["exam"]
    status: Literal["REQUIRES_REVIEW"]
    title: str = Field(min_length=1, max_length=150)
    parameters: ExamGenerationRequest
    total_points: int = Field(ge=1, le=120, strict=True)
    estimated_minutes: int = Field(ge=1, le=360, strict=True)
    questions: list[ExamQuestion] = Field(min_length=1, max_length=30)

    @model_validator(mode="after")
    def consistency(self) -> Self:
        if len(self.questions) != self.parameters.count:
            raise ValueError("Question count differs from request")
        if any(
            q.number != i
            or q.difficulty != self.parameters.difficulty
            or q.verification_spec.skill not in self.parameters.skill_ids
            for i, q in enumerate(self.questions, 1)
        ):
            raise ValueError("Question does not match selection, level or sequence")
        if len({q.id for q in self.questions}) != len(self.questions) or len(
            {q.statement for q in self.questions}
        ) != len(self.questions):
            raise ValueError("Duplicate exam question")
        if self.total_points != sum(q.points for q in self.questions):
            raise ValueError("Wrong total points")
        if self.estimated_minutes != sum(q.estimated_minutes for q in self.questions):
            raise ValueError("Wrong total estimated time")
        return self

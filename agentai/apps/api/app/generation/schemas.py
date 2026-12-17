from typing import Annotated, Literal, Self, TypeAlias

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, model_validator

from app.questions.models import Question
from app.questions.curriculum import CurriculumQuestion
from app.generation.catalogue import SKILLS
from app.generation.exam_schemas import ExamGenerationRequest, ExamWorksheet

MockQuestion = Question  # Compatibility name; Question is the single domain schema.


class GenerationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    topic: Literal["LINEAR_EQUATIONS"]
    kind: Literal["WORKSHEET"]
    difficulty: Literal["P0", "P1"]
    count: int = Field(ge=1, le=10, strict=True)
    duration_minutes: int = Field(ge=5, le=90, strict=True)
    seed: int = Field(ge=0, le=999999999, strict=True)


class MockWorksheet(BaseModel):
    model_config = ConfigDict(extra="forbid")
    schema_version: Literal["worksheet-v1"]
    template_version: Literal["linear-v1"]
    provider: Literal["mock", "ai-import"]
    status: Literal["REQUIRES_REVIEW"]
    title: str = Field(min_length=1, max_length=150)
    parameters: GenerationRequest
    total_points: int = Field(ge=1, le=20, strict=True)
    estimated_minutes: int = Field(ge=1, le=50, strict=True)
    questions: list[Question] = Field(min_length=1, max_length=10)

    @model_validator(mode="after")
    def check_consistency(self) -> Self:
        questions = self.questions
        if self.provider == "mock" and any(q.source_kind != "ORIGINAL" for q in questions):
            raise ValueError("Local worksheets cannot claim AI origin")
        if self.provider == "ai-import" and (len(questions) != 1 or self.parameters.seed != 0
                or any(q.source_kind != "GENERATED" for q in questions)):
            raise ValueError("An imported trial has one generated question and no replay seed")
        if len(questions) != self.parameters.count:
            raise ValueError("Question count differs from requested count")
        if any(q.number != i or q.difficulty != self.parameters.difficulty
               for i, q in enumerate(questions, 1)):
            raise ValueError("Question sequence or difficulty differs")
        if len({q.id for q in questions}) != len(questions):
            raise ValueError("Duplicate question identity")
        if self.total_points != sum(q.points for q in questions):
            raise ValueError("Wrong total points")
        if self.estimated_minutes != sum(q.estimated_minutes for q in questions):
            raise ValueError("Wrong total estimated time")
        return self


class CurriculumGenerationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    topic: Literal["BASIC_MATHEMATICS"]
    kind: Literal["WORKSHEET"]
    difficulty: Literal["P0", "P1"]
    count: int = Field(ge=1, le=30, strict=True)
    duration_minutes: int = Field(ge=5, le=180, strict=True)
    seed: int = Field(ge=0, le=999999999, strict=True)
    skill_ids: list[str] = Field(min_length=1, max_length=120)

    @model_validator(mode="after")
    def supported_selection(self) -> Self:
        if len(set(self.skill_ids)) != len(self.skill_ids) or any(skill not in SKILLS for skill in self.skill_ids):
            raise ValueError("Select distinct supported topics")
        return self


class CurriculumWorksheet(BaseModel):
    model_config = ConfigDict(extra="forbid")
    schema_version: Literal["worksheet-v2"]
    template_version: Literal["curriculum-v1"]
    provider: Literal["curriculum"]
    status: Literal["REQUIRES_REVIEW"]
    title: str = Field(min_length=1, max_length=150)
    parameters: CurriculumGenerationRequest
    total_points: int = Field(ge=1, le=120, strict=True)
    estimated_minutes: int = Field(ge=1, le=240, strict=True)
    questions: list[CurriculumQuestion] = Field(min_length=1, max_length=30)

    @model_validator(mode="after")
    def consistency(self) -> Self:
        if len(self.questions) != self.parameters.count:
            raise ValueError("Question count differs from request")
        if any(q.number != i or q.difficulty != self.parameters.difficulty
               or q.verification_spec.skill not in self.parameters.skill_ids
               for i, q in enumerate(self.questions, 1)):
            raise ValueError("Question does not match selection, level or sequence")
        if len({q.id for q in self.questions}) != len(self.questions):
            raise ValueError("Duplicate question identity")
        if self.total_points != sum(q.points for q in self.questions):
            raise ValueError("Wrong total points")
        if self.estimated_minutes != sum(q.estimated_minutes for q in self.questions):
            raise ValueError("Wrong total estimated time")
        return self


Worksheet: TypeAlias = Annotated[MockWorksheet | CurriculumWorksheet | ExamWorksheet, Field(discriminator="schema_version")]
GenerationParameters: TypeAlias = Annotated[GenerationRequest | CurriculumGenerationRequest | ExamGenerationRequest, Field(discriminator="topic")]


def parse_worksheet(value: object) -> MockWorksheet | CurriculumWorksheet | ExamWorksheet:
    return TypeAdapter(Worksheet).validate_python(value)
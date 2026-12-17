"""Versioned original exam-practice questions; historical question formats stay unchanged."""

import json
from typing import Literal, Self
from uuid import NAMESPACE_URL, uuid5
from pydantic import BaseModel, ConfigDict, Field, model_validator
from app.questions.curriculum import Parameter, SkillCode, Text
from app.questions.models import ScoringCriterion
from app.generation.exam_catalogue import EXAM_SKILLS, generate_exam_exercise


class ExamSpec(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    kind: Literal["EXAM"]
    skill: SkillCode
    seed: int = Field(ge=0, le=999999999)
    difficulty: Literal["P0", "P1"]
    parameters: dict[str, Parameter] = Field(min_length=1, max_length=20)

    @model_validator(mode="after")
    def known_skill(self) -> Self:
        if self.skill not in EXAM_SKILLS:
            raise ValueError("Unknown exam-practice topic")
        return self


def exam_id(spec: ExamSpec) -> str:
    value = json.dumps(spec.model_dump(), sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return str(uuid5(NAMESPACE_URL, "agentai:exam-v1:" + value))


class ExamQuestion(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    schema_version: Literal["question-v3"]
    id: str = Field(
        pattern=r"^[0-9a-f]{8}-[0-9a-f]{4}-5[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"
    )
    number: int = Field(ge=1, le=30)
    difficulty: Literal["P0", "P1"]
    skill_ids: list[str] = Field(min_length=1, max_length=1)
    answer_type: Literal["CHOICE", "TRUE_FALSE", "OPEN"]
    statement: str = Field(min_length=1, max_length=1800)
    answer: str = Field(min_length=1, max_length=300)
    solution_steps: list[Text] = Field(min_length=1, max_length=5)
    points: int = Field(ge=1, le=4)
    scoring_rubric: list[ScoringCriterion] = Field(min_length=1, max_length=4)
    estimated_minutes: int = Field(ge=1, le=12)
    assumptions: list[str] = Field(max_length=0)
    verification_spec: ExamSpec
    source_kind: Literal["ORIGINAL"]
    source_refs: list[str] = Field(max_length=0)
    template_version: Literal["exam-v1"]
    validator_status: Literal["REQUIRES_REVIEW"]
    validator_version: None
    review_reason: Literal["NOT_YET_VALIDATED"]

    @model_validator(mode="after")
    def canonical_input(self) -> Self:
        spec = self.verification_spec
        exercise = generate_exam_exercise(spec.skill, spec.seed, spec.difficulty)
        if (
            spec.parameters != exercise.parameters
            or self.id != exam_id(spec)
            or self.statement != exercise.statement
        ):
            raise ValueError("Question differs from canonical exam input")
        if self.difficulty != spec.difficulty or self.skill_ids != ["exam." + spec.skill]:
            raise ValueError("Inconsistent exam metadata")
        if (
            self.answer_type != exercise.format
            or self.points != exercise.points
            or self.estimated_minutes != exercise.estimated_minutes
        ):
            raise ValueError("Inconsistent exam format or scoring")
        if sum(item.points for item in self.scoring_rubric) != self.points:
            raise ValueError("Rubric points disagree")
        # Mathematical correctness and solution review are separate from schema validation.
        return self

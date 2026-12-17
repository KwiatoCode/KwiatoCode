"""Versioned catalogue questions; legacy linear questions remain unchanged."""
import json
from typing import Annotated, Literal, Self
from uuid import NAMESPACE_URL, uuid5

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from app.generation.catalogue import SKILLS, generate_exercise
from app.questions.models import ScoringCriterion

SkillCode = Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9_-]{0,79}$")]
Parameter = Annotated[int, Field(ge=-1_000_000_000, le=1_000_000_000, strict=True)]
Text = Annotated[str, StringConstraints(min_length=1, max_length=1500, pattern=r"\S")]


class CurriculumSpec(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    kind: Literal["CURRICULUM"]
    skill: SkillCode
    seed: int = Field(ge=0, le=999999999)
    difficulty: Literal["P0", "P1"]
    parameters: dict[str, Parameter] = Field(min_length=1, max_length=12)

    @model_validator(mode="after")
    def known_skill(self) -> Self:
        if self.skill not in SKILLS:
            raise ValueError("Unknown catalogue skill")
        return self


def curriculum_id(spec: CurriculumSpec) -> str:
    encoded = json.dumps(spec.model_dump(), sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return str(uuid5(NAMESPACE_URL, "agentai:curriculum-v1:" + encoded))


def curriculum_statement(statement: str, answer_format: str) -> str:
    return statement + "\n" + answer_format


class CurriculumQuestion(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    schema_version: Literal["question-v2"]
    id: str = Field(pattern=r"^[0-9a-f]{8}-[0-9a-f]{4}-5[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$")
    number: int = Field(ge=1, le=30)
    difficulty: Literal["P0", "P1"]
    skill_ids: list[str] = Field(min_length=1, max_length=1)
    answer_type: Literal["SHORT"]
    statement: str = Field(min_length=1, max_length=1000)
    answer: str = Field(min_length=1, max_length=300)
    solution_steps: list[Text] = Field(min_length=1, max_length=5)
    points: int = Field(ge=1, le=2)
    scoring_rubric: list[ScoringCriterion] = Field(min_length=1, max_length=2)
    estimated_minutes: int = Field(ge=1, le=8)
    assumptions: list[Text] = Field(min_length=1, max_length=5)
    verification_spec: CurriculumSpec
    source_kind: Literal["ORIGINAL"]
    source_refs: list[str] = Field(max_length=0)
    template_version: Literal["curriculum-v1"]
    validator_status: Literal["REQUIRES_REVIEW"]
    validator_version: None
    review_reason: Literal["NOT_YET_VALIDATED"]

    @model_validator(mode="after")
    def canonical_input(self) -> Self:
        spec = self.verification_spec
        exercise = generate_exercise(spec.skill, spec.seed, spec.difficulty)
        if (spec.parameters != exercise.parameters or self.id != curriculum_id(spec)
                or self.statement != curriculum_statement(exercise.statement, exercise.answer_format)):
            raise ValueError("Question differs from canonical input data")
        if self.difficulty != spec.difficulty or self.skill_ids != ["catalog." + spec.skill]:
            raise ValueError("Inconsistent catalogue metadata")
        points, minutes = (1, 2) if self.difficulty == "P0" else (2, 4)
        if self.points != points or self.estimated_minutes != minutes:
            raise ValueError("Inconsistent scoring or duration")
        if sum(item.points for item in self.scoring_rubric) != self.points:
            raise ValueError("Rubric points disagree")
        if self.assumptions != [exercise.answer_format]:
            raise ValueError("Answer format differs from the question")
        return self

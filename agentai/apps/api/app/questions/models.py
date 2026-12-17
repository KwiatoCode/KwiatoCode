from typing import Annotated, Literal, Self
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator
from app.questions.metadata import question_id, statement_for
from app.questions.origin import valid_origin
from app.questions.specification import LinearEquationSpec

NonemptyText = Annotated[str, StringConstraints(min_length=1, max_length=250, pattern=r"\S")]
Skill = Literal["linear-equations.one-step", "linear-equations.two-step"]


class ScoringCriterion(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    criterion: NonemptyText
    points: int = Field(ge=1, le=2)


class Question(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    schema_version: Literal["question-v1"]
    id: str = Field(pattern=r"^[0-9a-f]{8}-[0-9a-f]{4}-5[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$")
    number: int = Field(ge=1, le=10)
    difficulty: Literal["P0", "P1"]
    skill_ids: list[Skill] = Field(min_length=1, max_length=1)
    answer_type: Literal["SHORT"]
    statement: NonemptyText
    answer: str = Field(min_length=1, max_length=80, pattern=r"\S")
    solution_steps: list[NonemptyText] = Field(min_length=1, max_length=5)
    points: int = Field(ge=1, le=2)
    scoring_rubric: list[ScoringCriterion] = Field(min_length=1, max_length=2)
    estimated_minutes: int = Field(ge=1, le=5)
    assumptions: list[Literal["x ∈ ℝ"]] = Field(min_length=1, max_length=1)
    verification_spec: LinearEquationSpec
    source_kind: Literal["ORIGINAL", "GENERATED"]
    source_refs: list[str] = Field(max_length=1)
    template_version: Literal["linear-v1"]
    validator_status: Literal["REQUIRES_REVIEW"]
    validator_version: None
    review_reason: Literal["NOT_YET_VALIDATED"]

    @model_validator(mode="after")
    def check_metadata(self) -> Self:
        if not valid_origin(self.source_kind, self.source_refs):
            raise ValueError("Invalid question origin")
        spec = self.verification_spec
        p0 = spec.a == 1
        skill = "linear-equations.one-step" if p0 else "linear-equations.two-step"
        if self.id != question_id(spec) or self.statement != statement_for(spec):
            raise ValueError("Identity or statement differs from coefficient data")
        if self.difficulty != ("P0" if p0 else "P1") or self.skill_ids != [skill]:
            raise ValueError("Template, level and internal skill disagree")
        if self.points != (1 if p0 else 2) or self.estimated_minutes != (2 if p0 else 3):
            raise ValueError("Unexpected points or estimated time for template v1")
        if sum(item.points for item in self.scoring_rubric) != self.points:
            raise ValueError("Rubric points differ from question points")
        # Intentionally no solving here: a well-formed answer can still be wrong.
        return self

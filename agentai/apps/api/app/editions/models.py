from typing import Literal, Self
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field, model_validator
from app.questions.models import ScoringCriterion


class StudentQuestion(BaseModel):
    model_config = ConfigDict(extra="forbid")
    number: int = Field(ge=1, le=30, strict=True)
    statement: str = Field(min_length=1, max_length=1800)
    points: int = Field(ge=1, le=4, strict=True)


class TeacherQuestion(StudentQuestion):
    answer: str = Field(min_length=1, max_length=300)
    solution_steps: list[str] = Field(min_length=1, max_length=5)
    scoring_rubric: list[ScoringCriterion] = Field(min_length=1, max_length=5)


class EditionBase(BaseModel):
    model_config = ConfigDict(extra="forbid")
    schema_version: Literal["edition-v1"]
    id: UUID
    instructions: Literal["Rozwiąż równania w zbiorze liczb rzeczywistych. Zapisz obliczenia.", "Rozwiąż zadania. Zapisz obliczenia i uzasadnienia.", "Rozwiąż zadania. W zadaniach otwartych zapisz obliczenia i uzasadnienia."]
    duration_minutes: int = Field(ge=5, le=180, strict=True)
    estimated_minutes: int = Field(ge=1, le=360, strict=True)
    total_points: int = Field(ge=1, le=120, strict=True)


class StudentEdition(EditionBase):
    audience: Literal["STUDENT"]
    title: Literal["Równania liniowe — karta pracy", "Matematyka — karta pracy", "Matematyka — zadania maturalne"]
    questions: list[StudentQuestion] = Field(min_length=1, max_length=30)

    @model_validator(mode="after")
    def consistency(self) -> Self:
        check_questions(self.questions, self.total_points)
        return self


class TeacherEdition(EditionBase):
    audience: Literal["TEACHER"]
    title: str = Field(min_length=1, max_length=150)
    questions: list[TeacherQuestion] = Field(min_length=1, max_length=30)

    @model_validator(mode="after")
    def consistency(self) -> Self:
        check_questions(self.questions, self.total_points)
        return self


def check_questions(questions: list[StudentQuestion] | list[TeacherQuestion], points: int) -> None:
    if any(q.number != i for i, q in enumerate(questions, 1)):
        raise ValueError("Nonsequential questions")
    if points != sum(q.points for q in questions):
        raise ValueError("Wrong total points")

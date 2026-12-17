"""AI supplied the equation and answer; local code supplies steps and rubric."""
from fractions import Fraction
from uuid import UUID
from app.ai_live.models import Equation
from app.generation.schemas import GenerationRequest, MockWorksheet
from app.questions.metadata import question_id, statement_for
from app.questions.models import Question, ScoringCriterion
from app.questions.specification import LinearEquationSpec


def number(value: int | Fraction) -> str:
    return str(value).replace("-", "−")


def compile_worksheet(item: Equation, call_id: UUID) -> MockWorksheet:
    a, b, c = item.a, item.b, item.c
    answer = Fraction(item.answer_numerator, item.answer_denominator)
    coefficient = "x" if a == 1 else f"{number(a)}x"
    delta = "−" if b > 0 else "+"
    steps = [f"Od obu stron odejmij {b}." if b > 0 else f"Do obu stron dodaj {abs(b)}.",
             f"{coefficient} = {number(c)} {delta} {abs(b)} = {number(c - b)}"]
    rubric = [ScoringCriterion(criterion="Poprawne przekształcenie równania.", points=1)]
    if a != 1:
        steps += [f"Podziel obie strony przez {number(a)}.",
                  f"x = ({number(c - b)}) : ({number(a)}) = {number(answer)}"]
        rubric.append(ScoringCriterion(criterion="Poprawne wyznaczenie x.", points=1))
    spec = LinearEquationSpec(kind="LINEAR_EQUATION", variable="x", domain="REAL", a=a, b=b, c=c)
    question = Question(schema_version="question-v1", id=question_id(spec), number=1,
        difficulty="P0" if a == 1 else "P1",
        skill_ids=["linear-equations.one-step" if a == 1 else "linear-equations.two-step"],
        answer_type="SHORT", statement=statement_for(spec), answer=f"x = {number(answer)}",
        solution_steps=steps, points=1 if a == 1 else 2, scoring_rubric=rubric,
        estimated_minutes=2 if a == 1 else 3, assumptions=["x ∈ ℝ"], verification_spec=spec,
        source_kind="GENERATED", source_refs=[f"ai-call:{call_id}"], template_version="linear-v1",
        validator_status="REQUIRES_REVIEW", validator_version=None, review_reason="NOT_YET_VALIDATED")
    params = GenerationRequest(topic="LINEAR_EQUATIONS", kind="WORKSHEET", difficulty=question.difficulty,
                               count=1, duration_minutes=5, seed=0)
    return MockWorksheet(schema_version="worksheet-v1", template_version="linear-v1", provider="ai-import",
        status="REQUIRES_REVIEW", title="Równanie z próby AI — szkic do przeglądu", parameters=params,
        total_points=question.points, estimated_minutes=question.estimated_minutes, questions=[question])

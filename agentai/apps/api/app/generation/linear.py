"""Trusted templates, not a general mathematical validator."""
from app.questions.models import Question, ScoringCriterion
from app.questions.metadata import question_id
from app.questions.specification import LinearEquationSpec


def integer(value: int) -> str:
    return str(value).replace("-", "−")


def make_question(number: int, a: int, b: int, x: int) -> Question:
    c = a * x + b
    coefficient = "x" if a == 1 else f"{integer(a)}x"
    sign = "+" if b > 0 else "−"
    inverse = "−" if b > 0 else "+"
    instruction = (f"Od obu stron odejmij {b}." if b > 0
                   else f"Do obu stron dodaj {abs(b)}.")
    steps = [instruction, f"{coefficient} = {integer(c)} {inverse} {abs(b)} = {integer(a * x)}"]
    if a != 1:
        steps.extend([f"Podziel obie strony przez {integer(a)}.",
                      f"x = ({integer(a * x)}) : ({integer(a)}) = {integer(x)}"])
    spec = LinearEquationSpec(kind="LINEAR_EQUATION", variable="x", domain="REAL", a=a, b=b, c=c)
    rubric = [ScoringCriterion(criterion="Poprawne przekształcenie równania.", points=1)]
    if a != 1:
        rubric.append(ScoringCriterion(criterion="Poprawne wyznaczenie x.", points=1))
    return Question(
        schema_version="question-v1", id=question_id(spec),
        difficulty="P0" if a == 1 else "P1",
        skill_ids=["linear-equations.one-step" if a == 1 else "linear-equations.two-step"],
        answer_type="SHORT", assumptions=["x ∈ ℝ"], verification_spec=spec,
        scoring_rubric=rubric, source_kind="ORIGINAL", source_refs=[],
        template_version="linear-v1", validator_version=None, review_reason="NOT_YET_VALIDATED",
        number=number,
        statement=f"Rozwiąż równanie: {coefficient} {sign} {abs(b)} = {integer(c)}.",
        answer=f"x = {integer(x)}", solution_steps=steps,
        points=1 if a == 1 else 2, estimated_minutes=2 if a == 1 else 3,
        validator_status="REQUIRES_REVIEW",
    )

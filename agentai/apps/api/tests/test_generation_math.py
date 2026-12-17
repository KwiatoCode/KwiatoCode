"""Independent test-only solving. NOT an application validation status."""
import re
from fractions import Fraction

import pytest

from app.generation.schemas import GenerationRequest
from app.generation.service import generate_preview


def request(**changes):
    return GenerationRequest.model_validate({"topic": "LINEAR_EQUATIONS", "kind": "WORKSHEET",
        "difficulty": "P1", "count": 10, "duration_minutes": 30, "seed": 2027, **changes})


def solve_statement(statement):
    statement = statement.replace("−", "-")
    match = re.fullmatch(r"Rozwiąż równanie: (-?\d*)x ([+-]) (\d+) = (-?\d+)\.", statement)
    assert match, statement
    coefficient, sign, constant, rhs = match.groups()
    a = int(coefficient or "1")
    b = int(constant) * (1 if sign == "+" else -1)
    return Fraction(int(rhs) - b, a)


@pytest.mark.parametrize("difficulty", ["P0", "P1"])
def test_2000_generated_equations_have_independently_solved_answers(difficulty):
    for seed in range(100):
        sheet = generate_preview(request(difficulty=difficulty, seed=seed))
        assert sheet.status == "REQUIRES_REVIEW" and sheet.provider == "mock"
        assert len({q.statement for q in sheet.questions}) == 10
        assert len({q.answer for q in sheet.questions}) == 10
        for number, question in enumerate(sheet.questions, 1):
            answer = int(question.answer.split(" = ")[1].replace("−", "-"))
            assert solve_statement(question.statement) == answer
            assert question.solution_steps[-1].endswith(question.answer.split(" = ")[1])
            assert question.validator_status == "REQUIRES_REVIEW"
            assert question.number == number
            assert question.points == (1 if difficulty == "P0" else 2)
        assert sheet.total_points == sum(q.points for q in sheet.questions)
        assert sheet.estimated_minutes == sum(q.estimated_minutes for q in sheet.questions)


def test_replay_and_seed_and_count_behaviour():
    full = generate_preview(request())
    assert full == generate_preview(request())
    assert full.questions != generate_preview(request(seed=2028)).questions
    assert full.questions[:3] == generate_preview(request(count=3)).questions
    assert full.questions == generate_preview(request(duration_minutes=5)).questions
    assert generate_preview(request(seed=0, count=1)).questions
    assert generate_preview(request(seed=999999999)).questions

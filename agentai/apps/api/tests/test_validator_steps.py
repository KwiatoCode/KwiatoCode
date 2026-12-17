import pytest
from app.validation.service import validate_question
from validation_samples import sample


@pytest.mark.parametrize("index,text,status", [
    (0, "Do obu stron dodaj 3.", "REJECTED"),
    (0, "Od obu stron odejmij 2.", "REJECTED"),
    (1, "3x = 33 + 3 = 36", "REJECTED"),
    (1, "3x = 33 − 3 = 31", "REJECTED"),
    (1, "2x = 33 − 3 = 30", "REJECTED"),
    (1, "3x = 34 − 3 = 31", "REJECTED"),
    (2, "Podziel obie strony przez 0.", "REJECTED"),
    (2, "Podziel obie strony przez −3.", "REJECTED"),
    (3, "x = (30) : (0) = 10", "REJECTED"),
    (3, "x = (30) : (3) = 11", "REJECTED"),
    (3, "x = (40) : (4) = 10", "REJECTED"),
    (3, "x = (30) : (3) = 10/0", "REJECTED"),
    (0, "Zastosuj inną poprawną metodę.", "REQUIRES_REVIEW"),
    (1, "<script>alert(1)</script>", "REQUIRES_REVIEW"),
    (3, "x = eval('10')", "REQUIRES_REVIEW"),
])
def test_every_step_is_checked_even_with_correct_final_answer(index, text, status):
    q = sample().questions[0].model_copy(deep=True)
    q.solution_steps[index] = text
    result = validate_question(q)
    assert result.status == status
    assert next(c for c in result.checks if c.code == "ANSWER").status == "PASSED"


def test_unknown_rubric_and_incomplete_steps_need_review():
    q = sample().questions[0].model_copy(deep=True)
    q.scoring_rubric[0].criterion = "Użyj kalkulatora."
    assert validate_question(q).status == "REQUIRES_REVIEW"
    q = sample().questions[0].model_copy(update={"solution_steps": ["x = 10"]})
    assert validate_question(q).status == "REQUIRES_REVIEW"


def test_negative_divisor_zero_answer_and_negative_rhs():
    from app.generation.linear import make_question
    for a in (-9, -1, 1, 3, 9):
        for b in (-9, 9):
            for x in (-10, 0, 10):
                assert validate_question(make_question(1, a, b, x)).status == "VERIFIED"

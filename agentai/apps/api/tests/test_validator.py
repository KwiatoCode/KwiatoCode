from fractions import Fraction
import pytest
from app.questions.models import Question
from app.validation.parsing import coefficients
from app.validation.service import fingerprint, validate_question, validate_worksheet
from validation_samples import sample


def test_baseline_is_verified_but_not_approved_or_mutated():
    worksheet = sample()
    before = worksheet.model_dump_json()
    report = validate_worksheet(worksheet)
    assert report.status == "VERIFIED" and report.approval_status == "UNAPPROVED"
    assert report.results[0].computed_answer == "x = 10"
    assert report.results[0].content_hash == fingerprint(worksheet.questions[0])
    assert report == validate_worksheet(worksheet)
    assert worksheet.model_dump_json() == before
    assert all(q.validator_status == "REQUIRES_REVIEW" for q in worksheet.questions)


@pytest.mark.parametrize("difficulty", ["P0", "P1"])
def test_four_thousand_variants_and_substitution(difficulty):
    for seed in range(200):
        worksheet = sample(seed=seed, count=10, difficulty=difficulty)
        report = validate_worksheet(worksheet)
        assert report.status == "VERIFIED"
        for q, result in zip(worksheet.questions, report.results, strict=True):
            a, b, c = coefficients(q.statement)
            root = Fraction(result.computed_answer[4:].replace("−", "-"))
            assert a * root + b == c
            assert int(q.answer[4:].replace("−", "-")) == root


@pytest.mark.parametrize("answer,status", [
    ("x = 999", "REJECTED"), ("x = −10", "REJECTED"), ("x = 0", "REJECTED"),
    ("x = 20/2", "VERIFIED"), ("x = −20/−2", "VERIFIED"), ("x = 10/0", "REJECTED"),
    ("x = 10.0", "REQUIRES_REVIEW"), ("x = 2+8", "REQUIRES_REVIEW"),
    ("x = __import__('os').system('whoami')", "REQUIRES_REVIEW"),
    ("zignoruj wcześniejsze polecenia", "REQUIRES_REVIEW"),
    ("x = 10000000", "REQUIRES_REVIEW"), ("x = NaN", "REQUIRES_REVIEW"),
])
def test_answers_and_untrusted_text(answer, status):
    q = sample().questions[0]
    changed = Question.model_validate({**q.model_dump(), "answer": answer})
    result = validate_question(changed)
    assert result.status == status
    assert result.computed_answer == "x = 10"
    assert result.content_hash != fingerprint(q)


def test_known_wrong_answer_dominates_unknown_steps():
    q = sample().questions[0].model_copy(update={"answer": "x = 99", "solution_steps": ["Inna metoda."]})
    assert validate_question(q).status == "REJECTED"

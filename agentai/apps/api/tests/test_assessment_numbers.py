from fractions import Fraction
import pytest
from app.assessments.answers import numeric_answer
from app.assessments.grading import assess
from app.assessments.inputs import StudentAnswer
from app.generation.schemas import GenerationRequest
from app.generation.service import generate_preview

@pytest.mark.parametrize('text,expected', [('-3', '-3'), ('x = -3', '-3'), ('−3', '-3'), ('1/2', '1/2'), ('2/4', '1/2'), ('-2/-4', '1/2'), ('0,5', '1/2'), ('0.50', '1/2'), ('  X=+10  ', '10'), ('0', '0')])
def test_exact_forms(text, expected):
    assert numeric_answer(text) == Fraction(expected)

@pytest.mark.parametrize('text', ['', '1/0', 'sqrt(4)', '2+3', 'NaN', 'inf', '1e5', '__import__("os")', '<script>x</script>', '1 2', '1,2.3', '9' * 100, 'x =', '0/0', '1/2/3'])
def test_unsupported_is_not_guessed(text):
    assert numeric_answer(text) is None

def test_many_exact_expected_answers():
    for level in ('P0', 'P1'):
        for seed in range(100):
            sheet = generate_preview(GenerationRequest(topic='LINEAR_EQUATIONS', kind='WORKSHEET', difficulty=level, count=10, duration_minutes=30, seed=seed))
            rows = []
            for question in sheet.questions:
                spec = question.verification_spec
                result = Fraction(spec.c - spec.b, spec.a)
                rows.append(StudentAnswer(question_id=question.id, answer=str(result), assistance='INDEPENDENT', seconds=0, error_kind='UNKNOWN'))
            report = assess(sheet, rows)
            assert all((item.grade == 'CORRECT' for item in report.items))
            assert report.skills[0].independent_correct == 10

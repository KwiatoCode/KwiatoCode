from fractions import Fraction
from uuid import uuid4
import pytest
from pydantic import ValidationError
from app.ai_live.models import Equation
from app.ai_materials.worksheet import compile_worksheet
from app.generation.schemas import MockWorksheet
from app.questions.models import Question
from app.validation.service import validate_worksheet

def test_many_fractional_and_signed_compilations():
    call = uuid4()
    count = 0
    for a in [-9, -7, -2, 1, 2, 5, 9]:
        for b in [-9, -3, 1, 6, 9]:
            for c in range(-99, 100, 3):
                root = Fraction(c - b, a)
                eq = Equation(a=a, b=b, c=c, answer_numerator=root.numerator, answer_denominator=root.denominator)
                sheet = compile_worksheet(eq, call)
                assert validate_worksheet(sheet).status == 'VERIFIED'
                count += 1
    assert count == 2345

@pytest.mark.parametrize('change', [{'source_kind': 'ORIGINAL'}, {'source_refs': []}, {'source_refs': ['https://evil.example']}, {'source_refs': ['ai-call:not-a-uuid']}, {'source_refs': ['ai-call:' + str(uuid4()), 'extra']}])
def test_import_tags_cannot_be_stripped_or_injected(change):
    sheet = compile_worksheet(Equation(a=3, b=3, c=33, answer_numerator=10, answer_denominator=1), uuid4())
    with pytest.raises(ValidationError):
        Question.model_validate({**sheet.questions[0].model_dump(), **change})

@pytest.mark.parametrize('change', [{'provider': 'mock'}, {'provider': 'openai'}])
def test_import_provider_is_explicit(change):
    sheet = compile_worksheet(Equation(a=3, b=3, c=33, answer_numerator=10, answer_denominator=1), uuid4())
    with pytest.raises(ValidationError):
        MockWorksheet.model_validate({**sheet.model_dump(), **change})

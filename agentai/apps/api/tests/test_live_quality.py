import json
from fractions import Fraction
import pytest
from app.ai_live.mathematics import check_equation
from app.ai_live.models import Equation
from app.ai_live.prompt import EXAMPLES, PROMPT_VERSION
from app.ai_live.wire import payload
from live_samples import request, sample_policy
from tools.ai_quality_probe import main


def test_observed_wrong_answer_is_never_silently_corrected():
    eq = Equation(a=-7, b=3, c=24, answer_numerator=3, answer_denominator=7)
    original = eq.model_dump()
    result = check_equation(eq, 'P1')
    assert result.math_status == 'REJECTED'
    assert result.model_answer == 'x = 3/7' and result.calculated_answer == 'x = -3'
    assert eq.model_dump() == original
    corrected = eq.model_copy(update={'answer_numerator': -3, 'answer_denominator': 1})
    assert check_equation(corrected, 'P1').math_status == 'VERIFIED'


@pytest.mark.parametrize('level', ['P0', 'P1'])
def test_prompt_v2_exact_signs_and_fraction_semantics(level):
    policy = sample_policy()
    data = json.loads(payload(policy, request(policy, difficulty=level)))
    assert PROMPT_VERSION == 'linear-trial-v2' and PROMPT_VERSION in data['input']
    assert f'Level {level}.' in data['input']
    for fragment in ('x=(c-b)/a', 'x=p/q, NOT q/p', 'q>0', 'a*p+b*q=c*q'):
        assert fragment in data['instructions']
    assert data['store'] is False and data['tools'] == [] and data['tool_choice'] == 'none'
    assert data['text']['format']['strict'] is True
    assert data['max_output_tokens'] == policy.max_output_tokens
    assert set(data['text']['format']['schema']['properties']) == set(Equation.model_fields)


@pytest.mark.parametrize('example', EXAMPLES)
def test_examples_in_prompt_are_numerically_correct(example):
    eq = Equation(**example)
    result = check_equation(eq, 'P0' if eq.a == 1 else 'P1')
    assert result.math_status == 'VERIFIED'
    assert eq.a * eq.answer_numerator + eq.b * eq.answer_denominator == eq.c * eq.answer_denominator


@pytest.mark.parametrize('level', ['P0', 'P1'])
def test_maximum_configuration_request_stays_within_existing_budget(level):
    policy = sample_policy().model_copy(update={'model': 'm' * 100, 'max_output_tokens': 2048})
    raw = payload(policy, request(policy, difficulty=level))
    assert len(raw) < 4096 and b'sk-' not in raw


@pytest.mark.parametrize('a', [-9, -7, -2, 1, 2, 7, 9])
def test_boundary_signs_zero_and_fractions(a):
    for b in (-9, -1, 1, 9):
        for c in (-99, -9, -1, 0, 1, 9, 99):
            answer = Fraction(c - b, a)
            eq = Equation(a=a, b=b, c=c, answer_numerator=answer.numerator,
                          answer_denominator=answer.denominator)
            level = 'P0' if a == 1 else 'P1'
            assert check_equation(eq, level).math_status == 'VERIFIED'
            wrong = eq.model_copy(update={'answer_numerator': answer.numerator + 1})
            assert check_equation(wrong, level).math_status == 'REJECTED'


def test_runtime_probe_is_offline():
    main()

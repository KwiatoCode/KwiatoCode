"""Offline regression for prompt v2; never reads credentials or calls a provider."""
import json
from uuid import UUID
from app.ai_live.config import LivePolicy
from app.ai_live.mathematics import check_equation
from app.ai_live.models import Equation, TrialRequest
from app.ai_live.prompt import EXAMPLES, PROMPT_VERSION
from app.ai_live.wire import payload


def main() -> None:
    policy = LivePolicy()
    for level in ('P0', 'P1'):
        req = TrialRequest(request_id=UUID(int=1), difficulty=level,
                           policy_hash=policy.digest(), confirm_paid=True)
        raw = payload(policy, req)
        data = json.loads(raw)
        assert PROMPT_VERSION == 'linear-trial-v2' and PROMPT_VERSION in data['input']
        assert len(raw) <= 4096 and data['tools'] == [] and data['store'] is False
        assert 'x=(c-b)/a' in data['instructions'] and 'a*p+b*q=c*q' in data['instructions']
    for sample in EXAMPLES:
        level = 'P0' if sample['a'] == 1 else 'P1'
        assert check_equation(Equation(**sample), level).math_status == 'VERIFIED'
    wrong = Equation(a=-7, b=3, c=24, answer_numerator=3, answer_denominator=7)
    original = wrong.model_dump()
    rejected = check_equation(wrong, 'P1')
    assert rejected.math_status == 'REJECTED' and rejected.model_answer == 'x = 3/7'
    assert rejected.calculated_answer == 'x = -3' and wrong.model_dump() == original
    correct = wrong.model_copy(update={'answer_numerator': -3, 'answer_denominator': 1})
    assert check_equation(correct, 'P1').math_status == 'VERIFIED'
    print('AI QUALITY OFFLINE OK: prompt v2, examples, REJECTED 3/7 and VERIFIED -3; no model call.')


if __name__ == '__main__':
    main()

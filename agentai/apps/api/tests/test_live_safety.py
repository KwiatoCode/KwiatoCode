import json
from unittest.mock import Mock
from fractions import Fraction
import pytest
from pydantic import ValidationError
from app.ai_live import execution
from app.ai_live.config import LivePolicy
from app.ai_live.mathematics import check_equation
from app.ai_live.models import Equation
from app.ai_live.wire import payload
from live_samples import live_files, reply, request, sample_policy

@pytest.mark.parametrize('change', [{'enabled': 1}, {'operation_limit_grosz': True}, {'model': 'sk-secret'}, {'api_key': 'hidden'}, {'enabled': True}, {'timeout_seconds': 0}, {'max_output_tokens': 999999}])
def test_policy_rejects_unsafe_fields(change):
    with pytest.raises(ValidationError):
        LivePolicy.model_validate({**LivePolicy().model_dump(), **change})

def test_payload_is_fixed_and_small():
    p = sample_policy()
    raw = payload(p, request(p))
    data = json.loads(raw)
    assert data['store'] is False and data['tools'] == [] and (data['tool_choice'] == 'none')
    assert data['text']['format']['strict'] is True and data['max_output_tokens'] == 512 and (len(raw) < 4096)
    assert 'student' not in data['input'] and 'api_key' not in str(data)

@pytest.mark.parametrize('a', [-9, -3, 1, 2, 8])
@pytest.mark.parametrize('b', [-9, -1, 1, 9])
@pytest.mark.parametrize('c', [-99, 0, 99])
def test_exact_answers_and_mutation(a, b, c):
    x = Fraction(c - b, a)
    p = 'P0' if a == 1 else 'P1'
    eq = Equation(a=a, b=b, c=c, answer_numerator=x.numerator, answer_denominator=x.denominator)
    assert check_equation(eq, p).math_status == 'VERIFIED'
    assert check_equation(eq.model_copy(update={'answer_numerator': x.numerator + 1}), p).math_status == 'REJECTED'

def test_stale_configuration_and_key_failure_never_send(student_client, tmp_path, monkeypatch):
    p, path, key = live_files(tmp_path, monkeypatch)
    sender = Mock()
    monkeypatch.setattr(execution, 'send_response', sender)
    data = request(p).model_dump(mode='json')
    data['policy_hash'] = '0' * 64
    assert student_client.post('/ai/live/trial', json=data).status_code == 409
    key.unlink()
    data['policy_hash'] = p.digest()
    assert student_client.post('/ai/live/trial', json=data).status_code == 503
    sender.assert_not_called()

def test_no_token_no_query_and_no_key_leak(student_client, tmp_path, monkeypatch):
    live_files(tmp_path, monkeypatch)
    assert student_client.get('/ai/live/status?api_key=SECRET').status_code == 400
    assert student_client.get('/ai/live/status', headers={'X-AgentAI-Internal': 'wrong'}).status_code == 403
    assert 'sk-' not in student_client.get('/ai/live/status').text

def test_bad_live_policy_does_not_stop_templates(student_client, tmp_path, monkeypatch):
    _, path, _ = live_files(tmp_path, monkeypatch)
    path.write_text('{"secret":"do not echo"}')
    response = student_client.get('/ai/live/status')
    assert response.status_code == 503
    assert 'do not echo' not in response.text
    payload = {'topic': 'LINEAR_EQUATIONS', 'kind': 'WORKSHEET', 'difficulty': 'P1', 'count': 1, 'duration_minutes': 5, 'seed': 1}
    assert student_client.post('/generation/preview', json=payload).status_code == 200

def test_overrun_is_recorded_and_circuit_breaker_blocks(student_client, tmp_path, monkeypatch):
    p, _, _ = live_files(tmp_path, monkeypatch)
    sender = Mock(return_value=reply(usage={'input_tokens': 100000, 'output_tokens': 50}))
    monkeypatch.setattr(execution, 'send_response', sender)
    result = student_client.post('/ai/live/trial', json=request(p).model_dump(mode='json'))
    assert result.json()['state'] == 'OVERRUN'
    assert student_client.post('/ai/live/trial', json=request(p).model_dump(mode='json')).status_code == 409
    assert not student_client.get('/ai/live/status').json()['ready_for_trial']
    assert sender.call_count == 1

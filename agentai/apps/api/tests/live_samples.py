import json
from uuid import uuid4
from app.ai_live.config import LivePolicy
from app.ai_live.models import TrialRequest
from app.ai_live.wire import ProviderReply

def sample_policy():
    return LivePolicy(enabled=True, model='test-model', input_grosz_per_million=200, output_grosz_per_million=800, operation_limit_grosz=10, day_limit_grosz=100, month_limit_grosz=300)

def live_files(tmp_path, monkeypatch, enabled=True):
    policy = sample_policy().model_copy(update={'enabled': enabled})
    path = tmp_path / 'live.json'
    path.write_text(policy.model_dump_json())
    secret = tmp_path / 'key'
    secret.write_text('sk-' + 'X' * 40)
    monkeypatch.setenv('AGENTAI_AI_LIVE_FILE', str(path))
    monkeypatch.setenv('AGENTAI_OPENAI_KEY_FILE', str(secret))
    return (policy, path, secret)

def request(policy, **extra):
    data = {'request_id': uuid4(), 'difficulty': 'P1', 'policy_hash': policy.digest(), 'confirm_paid': True}
    return TrialRequest(**{**data, **extra})

def reply(answer=10, **extra):
    eq = {'a': 3, 'b': 3, 'c': 33, 'answer_numerator': answer, 'answer_denominator': 1}
    data = {'status': 'completed', 'usage': {'input_tokens': 100, 'output_tokens': 40}, 'output': [{'type': 'message', 'content': [{'type': 'output_text', 'text': json.dumps(eq)}]}]}
    return ProviderReply(json.dumps({**data, **extra}).encode(), 200)

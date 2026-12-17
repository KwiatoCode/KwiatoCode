import json
from hashlib import sha256
from unittest.mock import Mock
from uuid import UUID
from sqlalchemy.orm import Session
from app.ai_live import execution, reservation
from app.ai_live.prompt import PROMPT_VERSION
from app.ai_live.wire import ProviderReply
from app.db.models.ai_call import AICall
from live_samples import live_files, reply, request


def test_prompt_metadata_is_durable_before_send(student_client, db_engine, tmp_path, monkeypatch):
    policy, _, _ = live_files(tmp_path, monkeypatch)
    req = request(policy)
    def fake(key, body, timeout):
        with Session(db_engine) as session:
            row = session.get(AICall, req.request_id)
            assert row.state == 'PENDING'
            assert row.policy_snapshot == {**policy.model_dump(), 'prompt_version': PROMPT_VERSION,
                                           'payload_sha256': sha256(body).hexdigest()}
            assert key not in json.dumps(row.policy_snapshot)
        return reply()
    sender = Mock(side_effect=fake)
    monkeypatch.setattr(execution, 'send_response', sender)
    first = student_client.post('/ai/live/trial', json=req.model_dump(mode='json'))
    assert first.status_code == 200 and sender.call_count == 1
    monkeypatch.setattr(reservation, 'payload', Mock(side_effect=AssertionError('No second payload')))
    monkeypatch.setattr(reservation, 'PROMPT_VERSION', 'future-version')
    second = student_client.post('/ai/live/trial', json=req.model_dump(mode='json'))
    assert second.json() == first.json() and sender.call_count == 1
    with Session(db_engine) as session:
        assert session.get(AICall, req.request_id).policy_snapshot['prompt_version'] == PROMPT_VERSION


def test_observed_rejected_response_and_legacy_record_stay_unchanged(student_client, db_engine, tmp_path, monkeypatch):
    policy, _, _ = live_files(tmp_path, monkeypatch)
    data = request(policy).model_dump(mode='json')
    equation = {'a': -7, 'b': 3, 'c': 24, 'answer_numerator': 3, 'answer_denominator': 7}
    provider = json.loads(reply().data)
    provider['output'][0]['content'][0]['text'] = json.dumps(equation)
    provider['usage'] = {'input_tokens': 185, 'output_tokens': 27}
    sender = Mock(return_value=ProviderReply(json.dumps(provider).encode(), 200))
    monkeypatch.setattr(execution, 'send_response', sender)
    first = student_client.post('/ai/live/trial', json=data)
    assert first.status_code == 200 and first.json()['state'] == 'COMPLETE'
    assert first.json()['result']['math_status'] == 'REJECTED'
    assert first.json()['counted_grosz'] == 1
    with Session(db_engine) as session:
        row = session.get(AICall, UUID(data['request_id']))
        row.policy_snapshot = policy.model_dump()  # Old rows had no prompt metadata.
        session.commit()
    again = student_client.post('/ai/live/trial', json=data)
    assert again.json() == first.json() and sender.call_count == 1
    status = student_client.get('/ai/live/status').json()
    assert status['calls'][0]['result']['model_answer'] == 'x = 3/7'
    assert status['day_counted_grosz'] == 1 and status['month_counted_grosz'] == 1
    assert 'jeszcze potwierdzone' not in status['reason']
    assert 'klucza' in status['reason']

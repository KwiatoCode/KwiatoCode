import json
from datetime import UTC, datetime
from unittest.mock import Mock
import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.ai_live import execution
from app.ai_live.accounting import totals
from app.db.models.ai_call import AICall
from app.local_access import LOCAL_OWNER_ID
from live_samples import live_files, reply, request

@pytest.mark.parametrize('enabled,consent,expected', [(False, True, 409), (True, False, 422)])
def test_no_send_without_permission(student_client, tmp_path, monkeypatch, enabled, consent, expected):
    p, _, _ = live_files(tmp_path, monkeypatch, enabled)
    sender = Mock(side_effect=AssertionError('No paid call'))
    monkeypatch.setattr(execution, 'send_response', sender)
    data = request(p).model_dump(mode='json')
    data['confirm_paid'] = consent
    assert student_client.post('/ai/live/trial', json=data).status_code == expected
    sender.assert_not_called()

def test_persist_before_send_and_replay(student_client, db_engine, tmp_path, monkeypatch):
    p, _, _ = live_files(tmp_path, monkeypatch)
    data = request(p).model_dump(mode='json')
    calls = []

    def send(key, body, timeout):
        with Session(db_engine) as s:
            row = s.scalar(select(AICall))
            assert row.state == 'PENDING'
            assert row.counted_grosz == p.reserve()
        calls.append(body)
        return reply()
    monkeypatch.setattr(execution, 'send_response', send)
    result = student_client.post('/ai/live/trial', json=data)
    assert result.status_code == 200, result.text
    assert result.json()['result']['math_status'] == 'VERIFIED'
    assert result.json()['counted_grosz'] == 1
    assert student_client.post('/ai/live/trial', json=data).json() == result.json()
    assert len(calls) == 1
    changed = {**data, 'difficulty': 'P0'}
    assert student_client.post('/ai/live/trial', json=changed).status_code == 409
    status = student_client.get('/ai/live/status').json()
    assert len(status['calls']) == 1
    assert 'sk-' not in json.dumps(status)
    assert status['day_counted_grosz'] == 1

@pytest.mark.parametrize('provider_reply,state,math', [(reply(9), 'COMPLETE', 'REJECTED'), (reply(status='incomplete'), 'FAILED', None), (reply(usage=None), 'UNKNOWN', None)])
def test_failure_is_not_fake_success(student_client, tmp_path, monkeypatch, provider_reply, state, math):
    p, _, _ = live_files(tmp_path, monkeypatch)
    monkeypatch.setattr(execution, 'send_response', lambda *a: provider_reply)
    result = student_client.post('/ai/live/trial', json=request(p).model_dump(mode='json')).json()
    assert result['state'] == state
    if math:
        assert result['result']['math_status'] == math
    else:
        assert result['result'] is None
    assert result['counted_grosz'] > 0

def test_timeout_keeps_reservation_and_id(student_client, tmp_path, monkeypatch):
    p, _, _ = live_files(tmp_path, monkeypatch)
    sender = Mock(side_effect=TimeoutError('secret-value'))
    monkeypatch.setattr(execution, 'send_response', sender)
    data = request(p).model_dump(mode='json')
    result = student_client.post('/ai/live/trial', json=data)
    assert result.json()['state'] == 'UNKNOWN'
    assert result.json()['counted_grosz'] == p.reserve()
    assert 'secret-value' not in result.text
    assert student_client.post('/ai/live/trial', json=data).json() == result.json()
    assert sender.call_count == 1

def test_budget_blocks_before_transport(student_client, tmp_path, monkeypatch):
    p, path, _ = live_files(tmp_path, monkeypatch)
    p = p.model_copy(update={'day_limit_grosz': 10, 'month_limit_grosz': 10})
    path.write_text(p.model_dump_json())
    sender = Mock(side_effect=TimeoutError())
    monkeypatch.setattr(execution, 'send_response', sender)
    for _ in range(2):
        assert student_client.post('/ai/live/trial', json=request(p).model_dump(mode='json')).status_code == 200
    assert student_client.post('/ai/live/trial', json=request(p).model_dump(mode='json')).status_code == 429
    assert sender.call_count == 2

def test_unresolved_survives_midnight_and_month(student_client, db_engine, tmp_path, monkeypatch):
    p, _, _ = live_files(tmp_path, monkeypatch)
    monkeypatch.setattr(execution, 'send_response', Mock(side_effect=TimeoutError()))
    student_client.post('/ai/live/trial', json=request(p).model_dump(mode='json'))
    with Session(db_engine) as s:
        row = s.scalar(select(AICall))
        row.created_at = datetime(2020, 1, 1, tzinfo=UTC)
        s.commit()
        assert totals(s, LOCAL_OWNER_ID) == (p.reserve(), p.reserve(), p.reserve())

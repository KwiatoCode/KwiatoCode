from copy import deepcopy
from datetime import datetime, timezone
from uuid import UUID, uuid4
from unittest.mock import Mock
import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.db.models import Assessment
from assessment_samples import payload, setup_assessment
from approval_samples import confirmation
from material_samples import material_payload

@pytest.fixture(autouse=True)
def no_ai(monkeypatch):
    from app.ai_live import execution
    blocked = Mock(side_effect=AssertionError('Progress must not call a model'))
    monkeypatch.setattr(execution, 'send_response', blocked)
    yield
    blocked.assert_not_called()

def get(client, student):
    response = client.get(f"/students/{student['id']}/progress")
    assert response.status_code == 200, response.text
    assert response.headers['cache-control'] == 'no-store'
    assert response.headers['x-agentai-service'] == 'agentai-api'
    return response.json()

def test_empty_is_not_zero_performance(student_client):
    student, _, _ = setup_assessment(student_client)
    result = get(student_client, student)
    assert result['assessments'] == [] and result['has_older_records'] is False
    assert result['window_limit'] == 50 and len(result['skills']) == 2
    for skill in result['skills']:
        assert skill['total'] == 0 and skill['seconds_total'] is None
    assert result['student']['pseudonym'] == student['pseudonym']

def test_summary_uses_answers_not_average_percentages(student_client):
    student, material, data = setup_assessment(student_client)
    data['answers'][0].update(assistance='INDEPENDENT', seconds=0)
    data['answers'][1].update(answer='999', assistance='HINT', seconds=90, error_kind='CALCULATION')
    data['answers'][2]['answer'] = ''
    data['answers'][3].update(answer='sqrt(2)', assistance='GUIDED')
    assert student_client.post('/assessments', json=data).status_code == 201
    draft = student_client.post('/materials', json=material_payload()).json()
    ready = student_client.post(f"/materials/{draft['id']}/approve", json=confirmation(draft)).json()
    second = payload(student, ready)
    assert student_client.post('/assessments', json=second).status_code == 201
    other, _, foreign = setup_assessment(student_client)
    assert student_client.post('/assessments', json=foreign).status_code == 201
    result = get(student_client, student)
    assert len(result['assessments']) == 2
    assert {a['material_id'] for a in result['assessments']} == {material['id'], ready['id']}
    assert all((a['student_id'] != other['id'] for a in result['assessments']))
    s = result['skills'][1]
    assert (s['total'], s['correct'], s['incorrect'], s['unanswered'], s['unrecognized']) == (10, 7, 1, 1, 1)
    assert (s['independent_correct'], s['independent'], s['hinted'], s['guided'], s['assistance_unknown']) == (1, 1, 1, 1, 7)
    assert (s['timed'], s['seconds_total']) == (2, 90)
    assert get(student_client, other)['skills'][1]['total'] == 5

def test_retry_deduplicated_but_new_attempt_counted(student_client):
    student, _, data = setup_assessment(student_client)
    for code in (201, 200):
        assert student_client.post('/assessments', json=data).status_code == code
    assert get(student_client, student)['skills'][1]['total'] == 5
    data['request_id'] = str(uuid4())
    assert student_client.post('/assessments', json=data).status_code == 201
    assert get(student_client, student)['skills'][1]['total'] == 10

def test_get_cannot_modify_assessments_material_or_ai_costs(student_client, db_engine):
    student, material, data = setup_assessment(student_client)
    original = student_client.post('/assessments', json=data).json()
    before = student_client.get('/materials/' + material['id']).json()
    with Session(db_engine) as session:
        stored = deepcopy(session.get(Assessment, UUID(original['id'])).content)
    for _ in range(3):
        assert get(student_client, student)['assessments'][0]['id'] == original['id']
    assert student_client.get('/materials/' + material['id']).json() == before
    with Session(db_engine) as session:
        assert session.get(Assessment, UUID(original['id'])).content == stored

@pytest.mark.parametrize('count,older', [(49, False), (50, False), (51, True)])
def test_window_is_explicit_bounded_and_sorted(student_client, db_engine, count, older):
    student, _, data = setup_assessment(student_client)
    for _ in range(count):
        data['request_id'] = str(uuid4())
        assert student_client.post('/assessments', json=data).status_code == 201
    with Session(db_engine) as session:
        rows = session.scalars(select(Assessment).where(Assessment.student_id == UUID(student['id']))).all()
        for row in rows:
            row.created_at = datetime(2026, 9, 1, tzinfo=timezone.utc)
        session.commit()
        expected = sorted([str(row.id) for row in rows], reverse=True)[:50]
    result = get(student_client, student)
    assert result['has_older_records'] is older
    assert [a['id'] for a in result['assessments']] == expected
    assert result['skills'][1]['total'] == 5 * min(count, 50)

@pytest.mark.parametrize('kind', ['report', 'identity', 'hash'])
def test_damaged_record_is_503_not_empty_history(student_client, db_engine, kind):
    student, _, data = setup_assessment(student_client)
    response = student_client.post('/assessments', json=data).json()
    with Session(db_engine) as session:
        row = session.get(Assessment, UUID(response['id']))
        bad = deepcopy(row.content)
        if kind == 'report':
            bad['report']['skills'][0]['correct'] = 0
        if kind == 'identity':
            bad['request']['student_id'] = str(uuid4())
        if kind == 'hash':
            row.request_hash = '0' * 64
        row.content = bad
        session.commit()
    r = student_client.get(f"/students/{student['id']}/progress")
    assert r.status_code == 503 and 'assessments' not in r.text

@pytest.mark.parametrize('query', ['?offset=1', '?owner=another', '?offset=0&offset=1'])
def test_no_unknown_query(student_client, query):
    student, _, _ = setup_assessment(student_client)
    assert student_client.get(f"/students/{student['id']}/progress" + query).status_code == 400

def test_no_token_or_foreign_owner(student_client, db_engine):
    from app.db.models import User, StudentProfile
    student, _, _ = setup_assessment(student_client)
    path = f"/students/{student['id']}/progress"
    assert student_client.get(path, headers={'X-AgentAI-Internal': 'bad'}).status_code == 403
    assert student_client.post(path, json={}).status_code == 405
    assert student_client.get(f'/students/{uuid4()}/progress').status_code == 404
    with Session(db_engine) as session:
        owner = User(display_name='Synthetic other owner')
        session.add(owner)
        session.flush()
        row = session.get(StudentProfile, UUID(student['id']))
        row.owner_id = owner.id
        session.commit()
    assert student_client.get(path).status_code == 404

def test_both_skills_separated_and_no_time_means_null(student_client):
    student, _, p1 = setup_assessment(student_client)
    student_client.post('/assessments', json=p1)
    data = material_payload()
    data['worksheet'] = student_client.post('/generation/preview', json=dict(topic='LINEAR_EQUATIONS', kind='WORKSHEET', difficulty='P0', count=1, duration_minutes=5, seed=2027)).json()
    draft = student_client.post('/materials', json=data).json()
    ready = student_client.post(f"/materials/{draft['id']}/approve", json=confirmation(draft)).json()
    assert student_client.post('/assessments', json=payload(student, ready)).status_code == 201
    result = get(student_client, student)
    assert [(s['total'], s['seconds_total']) for s in result['skills']] == [(1, None), (5, None)]

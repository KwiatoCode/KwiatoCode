from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from uuid import UUID, uuid4
from unittest.mock import Mock
import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.db.models import PlanSessionEvent, StudyPlan
from app.study_plans.saving import save as save_plan
from app.study_plans.inputs import PlanCreate
from app.local_access import local_owner_id
from assessment_samples import setup_assessment

@pytest.fixture(autouse=True)
def no_model(monkeypatch):
    from app.ai_live import execution
    blocked = Mock(side_effect=AssertionError('Session observation must not call AI'))
    monkeypatch.setattr(execution, 'send_response', blocked)
    yield
    blocked.assert_not_called()

def setup_plan(client):
    student, material, answers = setup_assessment(client)
    request = dict(request_id=str(uuid4()), student_id=student['id'], start_date='2026-10-01',
        weeks=2, minutes_per_week=60, confirmed=True)
    response = client.post('/study-plans', json=request)
    assert response.status_code == 201, response.text
    plan = response.json()
    return plan, student, material, answers

def path(plan):
    return f"/study-plans/{plan['id']}/progress"

def change(number=1, status='DONE', revision=0):
    return dict(request_id=str(uuid4()), session_number=number, status=status, expected_revision=revision, confirmed=True)

def post(client, plan, data, code=201):
    r = client.post(path(plan), json=data)
    assert r.status_code == code, r.text
    assert r.headers['cache-control'] == 'no-store'
    return r.json()

def test_new_and_old_plans_begin_unmarked_without_writing(student_client, db_engine):
    plan, _, _, _ = setup_plan(student_client)
    result = student_client.get(path(plan))
    assert result.status_code == 200
    p = result.json()
    assert p['revision'] == 0
    assert [s['number'] for s in p['sessions']] == list(range(1, 7))
    assert all(s == dict(number=i+1, status='PLANNED', revision=0, marked_at=None) for i,s in enumerate(p['sessions']))
    with Session(db_engine) as session:
        assert session.scalar(select(func.count()).select_from(PlanSessionEvent)) == 0

def test_status_roundtrip_preserves_plan_and_material_and_grades(student_client):
    plan, student, material, answers = setup_plan(student_client)
    assessment = student_client.post('/assessments', json=answers).json()
    before = student_client.get(f"/students/{student['id']}/progress").json()
    a = post(student_client, plan, change())
    assert a['progress']['sessions'][0]['status'] == 'DONE'
    assert a['recorded_at'] == a['progress']['sessions'][0]['marked_at']
    b = post(student_client, plan, change(2, 'SKIPPED', 1))
    c = post(student_client, plan, change(1, 'PLANNED', 2))
    p = student_client.get(path(plan)).json()
    assert p == c['progress']
    assert p['revision'] == 3 and p['sessions'][0]['status'] == 'PLANNED' and p['sessions'][0]['revision'] == 3
    assert p['sessions'][1] == b['progress']['sessions'][1]
    assert student_client.get(f"/study-plans?student_id={student['id']}").json()['items'] == [plan]
    assert student_client.get(f"/materials/{material['id']}").json() == material
    assert student_client.get(f"/assessments/{assessment['id']}").json() == assessment
    after = student_client.get(f"/students/{student['id']}/progress").json()
    assert after['skills'] == before['skills'] and after['assessments'] == before['assessments']

def test_retry_after_later_change_does_not_undo_it(student_client, db_engine):
    plan, *_ = setup_plan(student_client)
    data = change()
    first = post(student_client, plan, data)
    assert post(student_client, plan, data, 200) == first
    latest = post(student_client, plan, change(1, 'SKIPPED', 1))
    repeated = post(student_client, plan, data, 200)
    for key in ('request_id', 'recorded_at', 'revision', 'status'):
        assert repeated[key] == first[key]
    assert repeated['progress'] == latest['progress']
    with Session(db_engine) as session:
        assert session.scalar(select(func.count()).select_from(PlanSessionEvent)) == 2

def test_stale_version_new_id_same_status_and_reused_id_are_conflicts(student_client):
    plan, *_ = setup_plan(student_client)
    data = change()
    original = post(student_client, plan, data)
    post(student_client, plan, change(2, 'DONE', 0), 409)
    post(student_client, plan, change(1, 'DONE', 1), 409)
    post(student_client, plan, {**data, 'status':'SKIPPED'}, 409)
    assert student_client.get(path(plan)).json() == original['progress']

@pytest.mark.parametrize(('field','value'), [
    ('session_number',0), ('session_number',13), ('session_number',True), ('session_number','1'),
    ('expected_revision',-1), ('expected_revision',True), ('expected_revision',2147483647),
    ('status','COMPLETE'), ('status','APPROVED'), ('confirmed',False), ('confirmed',1),
    ('request_id','bad'), ('owner_id',str(uuid4())), ('marked_at','2026-01-01'), ('score',100)])
def test_invalid_input_fails_before_write(student_client, field, value):
    plan, *_ = setup_plan(student_client)
    post(student_client, plan, {**change(),field:value},422)
    assert student_client.get(path(plan)).json()['revision'] == 0

def test_nonexistent_session_plan_token_and_query(student_client):
    plan, *_ = setup_plan(student_client)
    post(student_client, plan, change(7),422)
    assert student_client.get(f'/study-plans/{uuid4()}/progress').status_code == 404
    assert student_client.get(path(plan)+'?owner=someone').status_code == 400
    assert student_client.post(path(plan)+'?extra=1',json=change()).status_code == 400
    assert student_client.post(path(plan),json=change(),headers={'X-AgentAI-Internal':'bad'}).status_code == 403

def test_different_plans_even_for_same_student_are_isolated(student_client, db_engine):
    plan, student, _, _ = setup_plan(student_client)
    with Session(db_engine) as session:
        extra,_ = save_plan(session,local_owner_id(),PlanCreate(request_id=uuid4(),student_id=UUID(student['id']),
            start_date='2026-10-01',weeks=2,minutes_per_week=60,confirmed=True))
    other=extra.model_dump(mode='json')
    data=change()
    post(student_client,plan,data)
    assert student_client.get(path(other)).json()['revision']==0
    post(student_client,other,data,409)

def test_corrupt_event_does_not_become_planned(student_client, db_engine):
    plan, *_ = setup_plan(student_client)
    data = change()
    post(student_client, plan, data)
    with Session(db_engine) as session:
        row = session.get(PlanSessionEvent, UUID(data['request_id']))
        row.request_hash = '0' * 64
        session.commit()
    assert student_client.get(path(plan)).status_code == 503
    assert student_client.post(path(plan),json=change(2,'DONE',1)).status_code == 503

def test_corrupt_original_plan_blocks_observation(student_client, db_engine):
    plan,*_=setup_plan(student_client)
    with Session(db_engine) as session:
        row = session.get(StudyPlan, UUID(plan['id']))
        content = deepcopy(row.content)
        content['plan']['sessions'][0]['minutes'] += 1
        row.content = content
        session.commit()
    assert student_client.get(path(plan)).status_code==503
    assert student_client.post(path(plan),json=change()).status_code==503

def test_concurrent_same_request_is_one_event(student_client,db_engine):
    plan, *_ = setup_plan(student_client)
    data = change()
    with ThreadPoolExecutor(max_workers=2) as pool:
        results=list(pool.map(lambda _:student_client.post(path(plan),json=data),range(2)))
    assert sorted(r.status_code for r in results)==[200,201]
    assert results[0].json()==results[1].json()
    with Session(db_engine) as session:
        assert session.scalar(select(func.count()).select_from(PlanSessionEvent))==1

def test_concurrent_conflicting_decisions_do_not_overwrite(student_client,db_engine):
    plan,*_=setup_plan(student_client)
    with ThreadPoolExecutor(max_workers=2) as pool:
        results=list(pool.map(lambda d:student_client.post(path(plan),json=d),[change(),change(1,'SKIPPED')]))
    assert sorted(r.status_code for r in results)==[201,409]
    with Session(db_engine) as session:
        assert session.scalar(select(func.count()).select_from(PlanSessionEvent))==1

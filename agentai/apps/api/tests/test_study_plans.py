from copy import deepcopy
from datetime import date, timedelta
from uuid import UUID, uuid4
from unittest.mock import Mock
import pytest
from sqlalchemy import select, func
from sqlalchemy.orm import Session
from app.db.models import StudyPlan, Assessment
from app.study_plans.algorithm import compose
from app.study_plans.inputs import PlanParameters
from app.study_plans.models import PlanBasis
from assessment_samples import setup_assessment

@pytest.fixture(autouse=True)
def no_model(monkeypatch):
    from app.ai_live import execution
    blocked = Mock(side_effect=AssertionError('Plan must not contact AI'))
    monkeypatch.setattr(execution, 'send_response', blocked)
    yield
    blocked.assert_not_called()

def request_for(student):
    return dict(request_id=str(uuid4()), student_id=student['id'], start_date='2026-10-01', weeks=2, minutes_per_week=60, confirmed=True)

def create(client, data, code=201):
    response = client.post('/study-plans', json=data)
    assert response.status_code == code, response.text
    assert response.headers['cache-control'] == 'no-store'
    return response.json()

def history(client, student, offset=0):
    response = client.get(f"/study-plans?student_id={student['id']}&offset={offset}")
    assert response.status_code == 200, response.text
    return response.json()

def test_saved_empty_evidence_is_not_a_diagnosis(student_client):
    student, _, _ = setup_assessment(student_client)
    plan = create(student_client, request_for(student))
    assert plan['content']['basis']['assessment_ids'] == []
    assert {s['activity'] for s in plan['content']['sessions']} == {'CHECK'}
    assert len(plan['content']['sessions']) == 6
    assert history(student_client, student)['items'] == [plan]

def test_actual_results_drive_explicit_rules_and_preserve_data(student_client, db_engine):
    student, material, answers = setup_assessment(student_client)
    answers['answers'][0]['answer'] = '999'
    source = student_client.post('/assessments', json=answers).json()
    before = student_client.get(f"/materials/{material['id']}").json()
    plan = create(student_client, request_for(student))
    c = plan['content']
    assert c['basis']['assessment_ids'] == [source['id']]
    assert c['sessions'][0]['skill_id'] == 'linear-equations.two-step'
    assert c['sessions'][0]['activity'] == 'PRACTICE'
    assert c['basis']['skills'][1]['incorrect'] == 1
    assert student_client.get(f"/materials/{material['id']}").json() == before
    with Session(db_engine) as session:
        assert session.scalar(select(func.count()).select_from(Assessment)) == 1

@pytest.mark.parametrize('mode', ['unknown', 'independent', 'unrecognized', 'empty'])
def test_correctness_assistance_and_missing_answers_are_separate(student_client, mode):
    student, _, data = setup_assessment(student_client)
    for a in data['answers']:
        if mode == 'independent':
            a['assistance'] = 'INDEPENDENT'
        if mode == 'unrecognized':
            a['answer'] = 'sqrt(2)'
        if mode == 'empty':
            a['answer'] = ''
    assert student_client.post('/assessments', json=data).status_code == 201
    plan = create(student_client, request_for(student))
    expected = {'unknown': 'INDEPENDENCE', 'independent': 'REVIEW', 'unrecognized': 'CHECK', 'empty': 'CHECK'}[mode]
    sessions = [s for s in plan['content']['sessions'] if s['skill_id'] == 'linear-equations.two-step']
    assert all((s['activity'] == expected for s in sessions))
    assert plan['content']['basis']['skills'][1]['incorrect'] == 0

@pytest.mark.parametrize(('key', 'value'), [('weeks', 0), ('weeks', 5), ('weeks', True), ('minutes_per_week', 14), ('minutes_per_week', 181), ('minutes_per_week', '60'), ('start_date', '2026-02-30'), ('start_date', '2026-01-01T00:00:00Z'), ('start_date', 0), ('confirmed', False), ('confirmed', 1), ('student_id', 'bad'), ('owner_id', 'injected'), ('sessions', [])])
def test_invalid_parameters_and_injected_output_rejected(student_client, key, value):
    student, _, _ = setup_assessment(student_client)
    data = request_for(student)
    data[key] = value
    assert student_client.post('/study-plans', json=data).status_code == 422
    assert history(student_client, student)['total'] == 0

def test_retry_uses_original_evidence_even_after_new_assessment(student_client):
    student, _, answers = setup_assessment(student_client)
    data = request_for(student)
    old = create(student_client, data)
    assert student_client.post('/assessments', json=answers).status_code == 201
    assert create(student_client, data, 200) == old
    assert history(student_client, student)['total'] == 1
    changed = {**data, 'weeks': 3}
    assert student_client.post('/study-plans', json=changed).status_code == 409
    fresh = create(student_client, {**data, 'request_id': str(uuid4())})
    assert len(fresh['content']['basis']['assessment_ids']) == 1
    assert old['content']['basis']['assessment_ids'] == []

def test_isolation_unknown_profile_and_query(student_client):
    student, _, _ = setup_assessment(student_client)
    other, _, _ = setup_assessment(student_client)
    create(student_client, request_for(student))
    assert history(student_client, other)['total'] == 0
    missing = request_for(student)
    missing['student_id'] = str(uuid4())
    assert student_client.post('/study-plans', json=missing).status_code == 404
    for q in ('&owner=1', '&offset=0&offset=10'):
        assert student_client.get(f"/study-plans?student_id={student['id']}" + q).status_code == 400
    assert student_client.post('/study-plans?extra=1', json=request_for(student)).status_code == 400
    assert student_client.get(f"/study-plans?student_id={student['id']}", headers={'X-AgentAI-Internal': 'bad'}).status_code == 403

def test_list_paginates_without_hiding_old_plans(student_client):
    student, _, _ = setup_assessment(student_client)
    for _ in range(11):
        create(student_client, request_for(student))
    first = history(student_client, student)
    second = history(student_client, student, 10)
    assert first['total'] == second['total'] == 11
    assert len(first['items']) == 10 and len(second['items']) == 1
    assert not set((p['id'] for p in first['items'])) & set((p['id'] for p in second['items']))

def test_tampering_fails_closed_not_empty_history(student_client, db_engine):
    student, _, _ = setup_assessment(student_client)
    plan = create(student_client, request_for(student))
    with Session(db_engine) as session:
        row = session.get(StudyPlan, UUID(plan['id']))
        content = deepcopy(row.content)
        content['plan']['sessions'][0]['minutes'] = 999
        row.content = content
        session.commit()
    assert student_client.get(f"/study-plans?student_id={student['id']}").status_code == 503

def test_calendar_budget_and_determinism_for_1992_combinations(student_client):
    student, _, _ = setup_assessment(student_client)
    plan = create(student_client, request_for(student))
    basis = PlanBasis.model_validate(plan['content']['basis'])
    for start in ('2028-02-28', '2026-03-28', '2026-10-24'):
        for weeks in range(1, 5):
            for minutes in range(15, 181):
                parameters = PlanParameters(start_date=start, weeks=weeks, minutes_per_week=minutes)
                result = compose(parameters, basis, 'TEST')
                assert result == compose(parameters, basis, 'TEST')
                assert len(result.sessions) == weeks * 3
                assert result.end_date == date.fromisoformat(start) + timedelta(days=weeks * 7 - 1)
                for week in range(1, weeks + 1):
                    sessions = [s for s in result.sessions if s.week == week]
                    assert sum((s.minutes for s in sessions)) == minutes
                    assert all((5 <= s.minutes <= 60 and parameters.start_date <= s.date <= result.end_date for s in sessions))
                    assert len({s.skill_id for s in sessions}) == 2

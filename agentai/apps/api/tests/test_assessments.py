from copy import deepcopy
from uuid import uuid4
import pytest
from assessment_samples import setup_assessment

def test_roundtrip_grades_and_original_unchanged(student_client):
    client = student_client
    student, material, data = setup_assessment(client)
    data['answers'][0].update(assistance='INDEPENDENT', seconds=90)
    data['answers'][1].update(answer='999', error_kind='CALCULATION', assistance='HINT')
    data['answers'][2]['answer'] = ''
    data['answers'][3]['answer'] = 'sqrt(2)'
    response = client.post('/assessments', json=data)
    assert response.status_code == 201, response.text
    result = response.json()
    assert [r['grade'] for r in result['report']['items']] == ['CORRECT', 'INCORRECT', 'UNANSWERED', 'UNRECOGNIZED', 'CORRECT']
    skill = result['report']['skills'][0]
    assert (skill['correct'], skill['incorrect'], skill['unanswered'], skill['unrecognized'], skill['independent_correct']) == (2, 1, 1, 1, 1)
    assert client.get('/assessments/' + result['id']).json() == result
    assert client.post('/assessments', json=data).status_code == 200
    assert client.get('/materials/' + material['id']).json() == material
    page = client.get('/assessments', params={'material_id': material['id']}).json()
    assert page['total'] == 1 and page['items'] == [result]
    assert 'owner_id' not in response.text
    assert page['items'][0]['student_pseudonym'] == student['pseudonym']

@pytest.mark.parametrize('change', ['answer', 'student', 'material', 'hash', 'order', 'missing', 'duplicate', 'status', 'confirmed', 'seconds'])
def test_invalid_or_stale_request(student_client, change):
    _, material, data = setup_assessment(student_client)
    code = 422
    if change == 'answer':
        data['answers'][0]['answer'] = 'x' * 301
    if change == 'student':
        data['student_id'] = str(uuid4())
        code = 404
    if change == 'material':
        data['material_id'] = str(uuid4())
        code = 404
    if change == 'hash':
        data['expected_hash'] = '0' * 64
        code = 409
    if change == 'order':
        data['answers'].reverse()
    if change == 'missing':
        data['answers'].pop()
    if change == 'duplicate':
        data['answers'][1] = deepcopy(data['answers'][0])
    if change == 'status':
        data['report'] = {'correct': 5}
    if change == 'confirmed':
        data['confirmed'] = 1
    if change == 'seconds':
        data['answers'][0]['seconds'] = True
    assert student_client.post('/assessments', json=data).status_code == code
    assert student_client.get('/assessments', params={'material_id': material['id']}).json()['total'] == 0

def test_retry_changed_input_is_conflict(student_client):
    _, _, data = setup_assessment(student_client)
    assert student_client.post('/assessments', json=data).status_code == 201
    data['answers'][0]['answer'] = '123'
    assert student_client.post('/assessments', json=data).status_code == 409

def test_draft_is_blocked(student_client):
    from material_samples import material_payload
    from assessment_samples import payload
    student, _, _ = setup_assessment(student_client)
    draft = student_client.post('/materials', json=material_payload()).json()
    assert student_client.post('/assessments', json=payload(student, draft)).status_code == 409

def test_second_attempt_needs_explicit_new_id_and_keeps_history(student_client):
    _, material, data = setup_assessment(student_client)
    first = student_client.post('/assessments', json=data).json()
    data['request_id'] = str(uuid4())
    data['answers'][0]['answer'] = '999'
    second = student_client.post('/assessments', json=data).json()
    assert first['id'] != second['id']
    page = student_client.get('/assessments', params={'material_id': material['id']}).json()
    assert page['total'] == 2
    assert student_client.get('/assessments/' + first['id']).json() == first

@pytest.mark.parametrize('answer', ['1/2', '2/4', 'x = 0,5', '-2/-4'])
def test_imported_ai_fraction_assessed_without_model(student_client, db_engine, monkeypatch, answer):
    from ai_import_samples import source
    from sqlalchemy.orm import Session
    from assessment_samples import payload
    from approval_samples import confirmation
    from app.ai_live import execution
    from unittest.mock import Mock
    blocked = Mock(side_effect=AssertionError('No model calls permitted'))
    monkeypatch.setattr(execution, 'send_response', blocked)
    student, _, _ = setup_assessment(student_client)
    with Session(db_engine) as session:
        ident = source(session, 2, 1, 2, 1, 2).id
    material = student_client.post(f'/ai/live/trials/{ident}/material', json={'confirmed': True}).json()
    ready = student_client.post(f"/materials/{material['id']}/approve", json=confirmation(material)).json()
    data = payload(student, ready)
    data['answers'][0]['answer'] = answer
    response = student_client.post('/assessments', json=data)
    assert response.status_code == 201, response.text
    assert response.json()['report']['items'][0]['grade'] == 'CORRECT'
    blocked.assert_not_called()

def test_pagination_and_student_filter(student_client):
    student, material, data = setup_assessment(student_client)
    for _ in range(11):
        data['request_id'] = str(uuid4())
        assert student_client.post('/assessments', json=data).status_code == 201
    page = student_client.get('/assessments', params={'material_id': material['id'], 'student_id': student['id'], 'offset': 10}).json()
    assert page['total'] == 11 and len(page['items']) == 1
    assert student_client.get('/assessments', params={'material_id': material['id'], 'student_id': str(uuid4())}).status_code == 404


def test_api_query_and_token_guards(student_client):
    _, material, data = setup_assessment(student_client)
    assert student_client.post('/assessments?owner=other',json=data).status_code == 400
    assert student_client.get(f"/assessments?material_id={material['id']}&offset=0&offset=1").status_code == 400
    assert student_client.post('/assessments',json=data,headers={'X-AgentAI-Internal':'wrong'}).status_code == 403

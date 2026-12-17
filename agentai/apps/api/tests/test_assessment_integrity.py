from copy import deepcopy
from uuid import uuid4
from concurrent.futures import ThreadPoolExecutor
import pytest
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.db.models import Assessment, User, StudentProfile, GeneratedArtifact
from assessment_samples import setup_assessment

def test_two_equal_requests_have_one_row(student_client):
    _, material, data = setup_assessment(student_client)
    with ThreadPoolExecutor(2) as pool:
        results = list(pool.map(lambda _: student_client.post('/assessments', json=data), range(2)))
    assert sorted((r.status_code for r in results)) == [200, 201]
    assert results[0].json() == results[1].json()
    assert student_client.get('/assessments', params={'material_id': material['id']}).json()['total'] == 1

@pytest.mark.parametrize('kind', ['report', 'source', 'id', 'request'])
def test_tampered_stored_data_fails_closed(student_client, db_engine, kind):
    _, _, data = setup_assessment(student_client)
    result = student_client.post('/assessments', json=data).json()
    from uuid import UUID
    with Session(db_engine) as session:
        row = session.get(Assessment, UUID(result['id']))
        content = deepcopy(row.content)
        if kind == 'report':
            content['report']['items'][0]['grade'] = 'INCORRECT'
        if kind == 'source':
            content['material_title'] = 'changed'
        if kind == 'id':
            content['request']['student_id'] = str(uuid4())
        if kind == 'request':
            content['request']['answers'][0]['seconds'] = 123
        row.content = content
        session.commit()
    response = student_client.get('/assessments/' + result['id'])
    assert response.status_code == 503
    assert 'expected_answer' not in response.text

def test_other_owner_cannot_read_or_assess(student_client, db_engine):
    student, material, data = setup_assessment(student_client)
    result = student_client.post('/assessments', json=data).json()
    from uuid import UUID
    other = uuid4()
    with Session(db_engine) as session:
        session.add(User(id=other, display_name='Other', is_active=True))
        session.commit()
        session.query(Assessment).filter_by(id=UUID(result['id'])).delete()
        session.commit()
        row = session.get(StudentProfile, UUID(student['id']))
        row.owner_id = other
        session.get(GeneratedArtifact, UUID(material['id'])).owner_id = other
        session.commit()
    assert student_client.post('/assessments', json=data).status_code == 404
    assert student_client.get('/assessments', params={'material_id': material['id']}).status_code == 404

def test_readiness_needs_assessment_columns(db_engine):
    from app.db.readiness import check_database
    from sqlalchemy.exc import OperationalError
    with db_engine.begin() as conn:
        conn.execute(text('DROP TABLE assessments'))
    with pytest.raises(OperationalError):
        check_database(db_engine)

def test_actual_other_owner_row_is_hidden(student_client, db_engine):
    from uuid import UUID
    _, material, data = setup_assessment(student_client)
    value = student_client.post('/assessments', json=data).json()
    other, other_student, other_row = (uuid4(), uuid4(), uuid4())
    with Session(db_engine) as session:
        session.add(User(id=other, display_name='Other'))
        session.commit()
        session.add(StudentProfile(id=other_student, owner_id=other, pseudonym='Other test', exam_year=2027))
        session.commit()
        original = session.get(Assessment, UUID(value['id']))
        session.add(Assessment(id=other_row, owner_id=other, student_id=other_student, material_id=UUID(material['id']), request_hash=original.request_hash, content=deepcopy(original.content)))
        session.commit()
    assert student_client.get('/assessments/' + str(other_row)).status_code == 404
    assert student_client.get('/assessments', params={'material_id': material['id']}).json()['total'] == 1
    data['request_id'] = str(other_row)
    assert student_client.post('/assessments', json=data).status_code == 409

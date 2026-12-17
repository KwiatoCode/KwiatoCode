from copy import deepcopy
from fractions import Fraction
from unittest.mock import Mock
from uuid import uuid4
import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.ai_live import execution
from app.ai_materials.source import material_id
from app.db.models import GeneratedArtifact, User
from app.db.models.ai_call import AICall
from app.local_access import LOCAL_OWNER_ID
from app.materials.approval_integrity import review_hash
from app.materials.schemas import MaterialRead
from ai_import_samples import source

def url(ident):
    return f'/ai/live/trials/{ident}/material'

def record(row):
    return {column.name: deepcopy(getattr(row, column.name)) for column in row.__table__.columns}

@pytest.fixture(autouse=True)
def never_send(monkeypatch):
    sender = Mock(side_effect=AssertionError('Import must not contact the model'))
    monkeypatch.setattr(execution, 'send_response', sender)
    yield
    sender.assert_not_called()

@pytest.mark.parametrize('a,b,c,n,d', [(3, 3, 33, 10, 1), (-7, 3, 24, -3, 1), (2, 1, 2, 1, 2), (-3, -2, 0, -2, 3), (1, 9, -99, -108, 1), (9, -9, 99, 12, 1)])
def test_import_approval_and_separate_editions(student_client, db_engine, a, b, c, n, d):
    with Session(db_engine) as session:
        row = source(session, a, b, c, n, d)
        ident = row.id
        before = record(row)
    reply = student_client.post(url(ident), json={'confirmed': True})
    assert reply.status_code == 201, reply.text
    material = MaterialRead.model_validate(reply.json())
    assert material.id == material_id(LOCAL_OWNER_ID, ident)
    assert material.status == 'DRAFT' and material.content.approval is None
    assert material.validation_status == 'VERIFIED'
    worksheet = material.content.worksheet
    q = worksheet.questions[0]
    assert worksheet.provider == 'ai-import' and worksheet.parameters.seed == 0
    assert (q.verification_spec.a, q.verification_spec.b, q.verification_spec.c) == (a, b, c)
    assert Fraction(q.answer.replace('−', '-')[4:]) == Fraction(n, d)
    assert q.source_kind == 'GENERATED' and q.source_refs == [f'ai-call:{ident}']
    assert len(material.content.report.results[0].checks) == 6
    assert student_client.post(url(ident), json={'confirmed': True}).json() == reply.json()
    base = f'/materials/{material.id}'
    assert student_client.get(base + '/editions/student').status_code == 409
    approval = student_client.post(base + '/approve', json={'confirmed': True, 'expected_hash': review_hash(material)})
    assert approval.status_code == 200 and approval.json()['status'] == 'READY'
    assert student_client.post(url(ident), json={'confirmed': True}).json() == approval.json()
    pupil = student_client.get(base + '/editions/student').json()
    tutor = student_client.get(base + '/editions/teacher').json()
    assert set(pupil['questions'][0]) == {'number', 'statement', 'points'}
    assert pupil['questions'][0]['statement'] == tutor['questions'][0]['statement']
    assert 'source_refs' not in str(pupil) and 'ai-call:' not in str(pupil)
    assert tutor['questions'][0]['answer'] == q.answer
    with Session(db_engine) as session:
        assert record(session.get(AICall, ident)) == before
        assert session.scalar(select(func.count()).select_from(AICall)) == 1
        assert session.scalar(select(func.count()).select_from(GeneratedArtifact)) == 1

@pytest.mark.parametrize('updates', [{'state': v} for v in ['PENDING', 'FAILED', 'UNKNOWN', 'OVERRUN']] + [{'result': None}, {'error_code': 'FAIL'}])
def test_incomplete_blocked(student_client, db_engine, updates):
    with Session(db_engine) as s:
        ident = source(s, **updates).id
    assert student_client.post(url(ident), json={'confirmed': True}).status_code == 409
    with Session(db_engine) as s:
        assert s.scalar(select(func.count()).select_from(GeneratedArtifact)) == 0

@pytest.mark.parametrize('forge', [False, True])
def test_known_wrong_answer_never_silently_fixed(student_client, db_engine, forge):
    with Session(db_engine) as s:
        row = source(s, -7, 3, 24, 3, 7)
        ident = row.id
        if forge:
            row.result = {**row.result, 'math_status': 'VERIFIED'}
            s.commit()
        before = record(row)
    assert student_client.post(url(ident), json={'confirmed': True}).status_code == 409
    with Session(db_engine) as s:
        assert record(s.get(AICall, ident)) == before
        assert s.scalar(select(func.count()).select_from(GeneratedArtifact)) == 0

@pytest.mark.parametrize('field,value', [('statement', '3x + 3 = 34'), ('model_answer', 'x = 10/0'), ('model_answer', "exec('x')"), ('calculated_answer', 'x = 999'), ('checks', []), ('scope', 'ALL_MATH')])
def test_corrupt_record_blocked(student_client, db_engine, field, value):
    with Session(db_engine) as s:
        row = source(s)
        ident = row.id
        row.result = {**row.result, field: value}
        s.commit()
    assert student_client.post(url(ident), json={'confirmed': True}).status_code == 409

@pytest.mark.parametrize('body', [{}, {'confirmed': False}, {'confirmed': 1}, {'confirmed': 'true'}, {'confirmed': True, 'worksheet': {}}, {'confirmed': True, 'state': 'READY'}, {'confirmed': True, 'owner_id': str(LOCAL_OWNER_ID)}])
def test_explicit_write_only(student_client, body):
    assert student_client.post(url(uuid4()), json=body).status_code == 422

def test_owner_isolation_and_no_token(student_client, db_engine):
    with Session(db_engine) as s:
        owner = uuid4()
        s.add(User(id=owner, display_name='Other'))
        s.commit()
        ident = source(s, owner=owner).id
    assert student_client.post(url(ident), json={'confirmed': True}).status_code == 404
    assert student_client.post(url(uuid4()), json={'confirmed': True}).status_code == 404
    assert student_client.post(url(ident), json={'confirmed': True}, headers={'X-AgentAI-Internal': 'wrong'}).status_code == 403
    assert student_client.post(url(ident) + '?arbitrary=1', json={'confirmed': True}).status_code == 400

def test_generic_save_cannot_forge_ai_origin(student_client, db_engine):
    with Session(db_engine) as s:
        ident = source(s).id
    imported = student_client.post(url(ident), json={'confirmed': True}).json()
    body = {'request_id': str(uuid4()), 'title': 'Fake', 'worksheet': imported['content']['worksheet']}
    assert student_client.post('/materials', json=body).status_code == 409
    body['worksheet']['provider'] = 'mock'
    assert student_client.post('/materials', json=body).status_code == 422

def test_works_when_ai_disabled_and_key_missing(student_client, db_engine, monkeypatch):
    with Session(db_engine) as s:
        ident = source(s).id
    monkeypatch.delenv('AGENTAI_AI_LIVE_FILE', raising=False)
    monkeypatch.delenv('AGENTAI_OPENAI_KEY_FILE', raising=False)
    assert student_client.post(url(ident), json={'confirmed': True}).status_code == 201

def test_preexisting_conflict_not_overwritten(student_client, db_engine):
    with Session(db_engine) as s:
        ident = source(s).id
        mid = material_id(LOCAL_OWNER_ID, ident)
        s.add(GeneratedArtifact(id=mid, owner_id=LOCAL_OWNER_ID, title='Different', status='DRAFT', content={}))
        s.commit()
    assert student_client.post(url(ident), json={'confirmed': True}).status_code == 409
    with Session(db_engine) as s:
        assert s.get(GeneratedArtifact, mid).title == 'Different'

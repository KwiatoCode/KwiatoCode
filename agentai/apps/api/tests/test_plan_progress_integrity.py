from uuid import UUID, uuid4
import pytest
from sqlalchemy import inspect, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.db.models import PlanSessionEvent, StudyPlan, User
from app.plan_progress.models import SessionChange
from app.plan_progress.reading import snapshot
from app.plan_progress.saving import save
from app.local_access import local_owner_id
from test_plan_progress import setup_plan, change, post, path

def test_foreign_owner_is_hidden_on_both_methods(student_client, db_engine):
    plan,*_ = setup_plan(student_client)
    # Another active owner cannot retrieve or mark a plan it does not own.
    from fastapi import HTTPException
    other=uuid4()
    with Session(db_engine) as session:
        from app.plan_progress.reading import owned_plan
        # Use existing owner factory fields, not a crafted user fixture.
        owner=session.get(User,local_owner_id())
        row=User(id=other,display_name='Other test',is_active=True)
        session.add(row)
        session.commit()
        assert owner.id != other
        with pytest.raises(HTTPException) as ex:
            owned_plan(session, other, UUID(plan['id']))
        assert ex.value.status_code==404
        with pytest.raises(HTTPException) as ex:
            save(session, other, UUID(plan['id']), SessionChange.model_validate(change()))
        assert ex.value.status_code==404

def test_model_and_migration_add_expected_constraints(db_engine):
    info=inspect(db_engine)
    assert {'uq_plan_event_revision'} <= {c['name'] for c in info.get_unique_constraints('plan_session_events')}
    assert {c['name'] for c in info.get_check_constraints('plan_session_events')} == {'ck_plan_event_number','ck_plan_event_revision','ck_plan_event_status'}
    assert {c['name'] for c in info.get_foreign_keys('plan_session_events')} == {'fk_session_event_plan'}

@pytest.mark.parametrize(('key','value'), [('session_number',0),('session_number',13),('revision',0),('status','READY'),('plan_id',uuid4())])
def test_database_constraints_cannot_be_bypassed(student_client,db_engine,key,value):
    plan,*_=setup_plan(student_client)
    values=dict(id=uuid4(),plan_id=UUID(plan['id']),session_number=1,revision=1,status='DONE',request_hash='a'*64)
    values[key]=value
    with Session(db_engine) as session:
        session.add(PlanSessionEvent(**values))
        with pytest.raises(IntegrityError):
            session.commit()
        session.rollback()

def test_repeated_session_changes_do_not_hide_older_other_session(student_client,db_engine):
    plan,*_=setup_plan(student_client)
    post(student_client,plan,change(2,'SKIPPED'))
    for revision in range(1,25):
        post(student_client,plan,change(1,'DONE' if revision%2 else 'PLANNED',revision))
    p=student_client.get(path(plan)).json()
    assert p['revision']==25 and p['sessions'][1]['status']=='SKIPPED' and p['sessions'][1]['revision']==1
    with Session(db_engine) as session:
        assert len(session.scalars(select(PlanSessionEvent)).all())==25
        original=session.get(StudyPlan,UUID(plan['id']))
        assert snapshot(session,original).model_dump(mode='json')==p

def test_existing_plan_read_is_byte_for_byte_unchanged(student_client,db_engine):
    plan,*_=setup_plan(student_client)
    with db_engine.connect() as c:
        before=c.execute(text('SELECT content, content_hash, request_hash, created_at FROM study_plans')).all()
    post(student_client,plan,change())
    with db_engine.connect() as c:
        assert c.execute(text('SELECT content, content_hash, request_hash, created_at FROM study_plans')).all()==before

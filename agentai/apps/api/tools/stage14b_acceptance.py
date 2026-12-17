"""Acceptance only: empty, isolated PostgreSQL; never the application database."""
import os
import sys
from uuid import uuid4

from alembic import command
from sqlalchemy import inspect, text
from sqlalchemy.orm import Session

from app.db.engine import get_engine
from app.db.models import StudentProfile
from app.local_access import local_owner_id
from app.study_plans.inputs import PlanCreate
from app.study_plans.saving import save
from tools.local_owner import initialize_owner
from tools.migrate import migration_config


def require_acceptance():
    if os.environ.get('AGENTAI_ACCEPTANCE') != '1':
        raise RuntimeError('Only the isolated acceptance stack is allowed')
    if os.environ.get('AGENTAI_DB_PASSWORD_FILE') != '/run/acceptance/password':
        raise RuntimeError('Only the synthetic acceptance configuration is allowed')
    engine = get_engine()
    if engine.dialect.name != 'postgresql' or engine.url.host != 'postgres':
        raise RuntimeError('Expected the dedicated PostgreSQL service')
    return engine


def no_ai(engine):
    with engine.connect() as connection:
        if connection.scalar(text('SELECT count(*) FROM ai_calls')) != 0:
            raise RuntimeError('Acceptance must not create AI calls or costs')
    print('ACCEPTANCE AI OK: no calls and no cost records.')


def main():
    engine = require_acceptance()
    if sys.argv[1:] == ['--verify-no-ai']:
        no_ai(engine)
        return
    if sys.argv[1:]:
        raise RuntimeError('Unsupported arguments')
    if inspect(engine).get_table_names():
        raise RuntimeError('Refusing migration: acceptance requires an EMPTY database')
    with engine.begin() as connection:
        config = migration_config()
        config.attributes['connection'] = connection
        command.upgrade(config, 'stage14a_001')
    initialize_owner(engine)
    student_id = uuid4()
    with Session(engine) as session:
        session.add(StudentProfile(id=student_id, owner_id=local_owner_id(),
            pseudonym='ACCEPTANCE migration 14a', exam_year=2027, target_percent=60,
            lessons_per_week=1, study_minutes_per_week=60))
        session.commit()
        plan, created = save(session, local_owner_id(), PlanCreate(request_id=uuid4(),
            student_id=student_id, start_date='2026-10-01', weeks=2,
            minutes_per_week=60, confirmed=True))
        assert created and len(plan.content.sessions) == 6
    queries = [
        'SELECT id, content::text, content_hash, request_hash, created_at FROM study_plans ORDER BY id',
        'SELECT * FROM student_profiles ORDER BY id',
        'SELECT * FROM users ORDER BY id',
    ]
    with engine.connect() as connection:
        before = [connection.execute(text(query)).all() for query in queries]
    with engine.begin() as connection:
        config = migration_config()
        config.attributes['connection'] = connection
        command.upgrade(config, 'head')
    with engine.connect() as connection:
        assert connection.scalar(text('SELECT version_num FROM alembic_version')) == 'stage14b_001'
        assert connection.scalar(text('SELECT count(*) FROM plan_session_events')) == 0
        assert [connection.execute(text(query)).all() for query in queries] == before
    no_ai(engine)
    print('ACCEPTANCE MIGRATION OK: PostgreSQL 14a -> 14b; existing synthetic plan and profiles unchanged.')


if __name__ == '__main__':
    main()

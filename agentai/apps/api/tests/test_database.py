from sqlalchemy import Engine, inspect
from sqlalchemy.orm import Session

from app.db.models import GeneratedArtifact, StudentProfile, User
from app.db.readiness import check_database
from tools.db_roundtrip import verify_roundtrip


def test_migrations_create_only_expected_tables(db_engine: Engine) -> None:
    assert set(inspect(db_engine).get_table_names()) == {
        "teaching_grants", "learning_sessions", "tutor_calls", "auth_accounts", "auth_sessions", "auth_login_guards", "users", "student_profiles", "generated_artifacts", "alembic_version", "ai_calls", "assessments", "study_plans", "plan_session_events",
    }
    check_database(db_engine)


def test_roundtrip_constraints_and_rollback(db_engine: Engine) -> None:
    verify_roundtrip(db_engine)
    with Session(db_engine) as session:
        for model in (User, StudentProfile, GeneratedArtifact):
            assert session.query(model).count() == 0

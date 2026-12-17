"""Synthetic accounts only; requires the isolated acceptance environment."""
from app.tutoring.models import TutorCall
import os
import sys
from uuid import UUID
from alembic import command
from tools.migrate import migration_config
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.auth.models import Account, LoginSession
from app.auth.passwords import hash_password
from app.db.engine import get_engine
from app.db.models import StudentProfile, User, AICall, GeneratedArtifact


MARKER_OWNER = UUID("00000000-0000-4000-8000-000000000017")
MARKER_STUDENT = UUID("00000000-0000-4000-8000-000000000018")
MARKER_MATERIAL = UUID("00000000-0000-4000-8000-000000000019")


def prepare_legacy():
    if os.environ.get("AGENTAI_ACCEPTANCE") != "1" or os.environ.get("AGENTAI_PUBLIC_ORIGIN") != "https://tutor.example.test":
        raise RuntimeError("Isolated acceptance only.")
    with get_engine().begin() as connection:
        config = migration_config()
        config.attributes["connection"] = connection
        command.upgrade(config, "stage14b_001")
    with Session(get_engine()) as session:
        if session.scalar(select(func.count()).select_from(User)):
            raise RuntimeError("Legacy fixture requires an empty isolated database.")
        session.add(User(id=MARKER_OWNER, display_name="PRE-MIGRATION-TEST"))
        session.flush()
        session.add(StudentProfile(id=MARKER_STUDENT, owner_id=MARKER_OWNER, pseudonym="PRESERVE-TEST", exam_year=2027))
        session.add(GeneratedArtifact(id=MARKER_MATERIAL, owner_id=MARKER_OWNER, title="PRESERVE-TEST", status="DRAFT", content={"synthetic_marker": "unchanged"}))
        session.commit()
    print("Legacy 14b synthetic data prepared in isolated PostgreSQL.")


def main():
    if os.environ.get("AGENTAI_ACCEPTANCE") != "1" or os.environ.get("AGENTAI_PUBLIC_ORIGIN") != "https://tutor.example.test":
        raise RuntimeError("Only the isolated acceptance stack is allowed.")
    with Session(get_engine()) as session:
        if session.scalar(select(func.count()).select_from(User)) != 1:
            raise RuntimeError("Unexpected fixture database.")
        owner = session.get(User, MARKER_OWNER)
        student = session.get(StudentProfile, MARKER_STUDENT)
        material = session.get(GeneratedArtifact, MARKER_MATERIAL)
        assert owner is not None and owner.display_name == "PRE-MIGRATION-TEST"
        assert student is not None and student.owner_id == MARKER_OWNER and student.pseudonym == "PRESERVE-TEST"
        assert material is not None and material.content == {"synthetic_marker": "unchanged"} and material.status == "DRAFT"
        print("PostgreSQL 14b -> learning_001 preserved existing owner, student and material.")
        encoded = hash_password("acceptance-password-ONLY")
        first, second = User(display_name="Teacher TEST"), User(display_name="Other TEST")
        session.add_all([first, second])
        session.flush()
        own = StudentProfile(owner_id=first.id, pseudonym="OWN-PROFILE-TEST", exam_year=2027)
        foreign = StudentProfile(owner_id=second.id, pseudonym="FOREIGN-PROFILE-TEST", exam_year=2027)
        session.add_all([own, foreign])
        session.flush()
        session.add_all([
            Account(username="teacher", password_hash=encoded, role="TEACHER", owner_id=first.id, active=True, must_change_password=False),
            Account(username="learner", password_hash=encoded, role="STUDENT", owner_id=first.id, student_id=own.id, active=True, must_change_password=True),
            Account(username="other", password_hash=encoded, role="STUDENT", owner_id=second.id, student_id=foreign.id, active=True, must_change_password=False)])
        session.commit()
        assert session.scalar(select(func.count()).select_from(AICall)) == 0
        assert session.scalar(select(func.count()).select_from(TutorCall)) == 0
        assert session.scalar(select(func.count()).select_from(LoginSession)) == 0
    print("SYNTHETIC INTERNET FIXTURE OK. AI ledger empty.")


if __name__ == "__main__":
    if sys.argv[1:] == ["--prepare14b"]:
        prepare_legacy()
    elif sys.argv[1:] == ["--verify-no-ai"]:
        if os.environ.get("AGENTAI_ACCEPTANCE") != "1" or os.environ.get("AGENTAI_PUBLIC_ORIGIN") != "https://tutor.example.test":
            raise RuntimeError("Isolated acceptance only.")
        with Session(get_engine()) as session:
            assert session.scalar(select(func.count()).select_from(AICall)) == 0
            assert session.scalar(select(func.count()).select_from(TutorCall)) == 0
        print("NO PAID AI CALLS: empty ledger.")
    elif not sys.argv[1:]:
        main()
    else:
        raise SystemExit(2)

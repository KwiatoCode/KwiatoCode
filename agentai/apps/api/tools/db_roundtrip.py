"""Synthetic rows only. An outer transaction ALWAYS rolls back the test."""
from uuid import uuid4

from sqlalchemy import Engine, select
from sqlalchemy.orm import Session

from app.db.models import GeneratedArtifact, StudentProfile, User
from tools.db_examples import reject_invalid_rows


def verify_roundtrip(engine: Engine) -> None:
    owner_id, other_id = uuid4(), uuid4()
    with engine.connect() as connection:
        transaction = connection.begin()
        try:
            with Session(bind=connection, join_transaction_mode="rollback_only") as session:
                session.add_all([User(id=owner_id, display_name="TEST techniczny"),
                                 User(id=other_id, display_name="TEST drugi właściciel")])
                session.flush()
                student = StudentProfile(owner_id=owner_id, pseudonym="Zażółć — TEST", exam_year=2027)
                session.add(student)
                session.flush()
                student_id = student.id
                artifact = GeneratedArtifact(owner_id=owner_id, student_id=student_id,
                                             title="Test zapisu", content={"test": "ąęłóźż"})
                session.add(artifact)
                session.flush()
                session.refresh(artifact)
                if artifact.status != "DRAFT" or artifact.content != {"test": "ąęłóźż"}:
                    raise RuntimeError("Roundtrip JSON or default status failed")
                student.pseudonym = "Uczeń — tylko test"
                session.flush()
                session.refresh(student)
                if student.pseudonym != "Uczeń — tylko test" or student.target_percent != 60:
                    raise RuntimeError("Roundtrip student failed")
                reject_invalid_rows(session, owner_id, other_id, student_id)
                artifact_id = artifact.id
                session.delete(artifact)
                session.flush()
                if session.get(GeneratedArtifact, artifact_id) is not None:
                    raise RuntimeError("Delete test failed")
                print("ORM OK: INSERT / SELECT / UPDATE / DELETE; UUID, JSON, UTF-8")
        finally:
            if transaction.is_active:
                transaction.rollback()
    with Session(engine) as session:
        if session.scalar(select(User.id).where(User.id.in_([owner_id, other_id]))) is not None:
            raise RuntimeError("Test records were not rolled back")
    print("ROLLBACK OK: test nie pozostawil danych uczniow.")

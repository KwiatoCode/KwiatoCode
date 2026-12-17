from uuid import uuid4

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.models import GeneratedArtifact, StudentProfile


def reject_invalid_rows(session: Session, owner_id, other_owner_id, student_id) -> None:
    cases = [
        ("nonexistent owner", StudentProfile(owner_id=uuid4(), pseudonym="Test", exam_year=2027)),
        ("target > 100", StudentProfile(owner_id=owner_id, pseudonym="Test", exam_year=2027, target_percent=101)),
        ("empty pseudonym", StudentProfile(owner_id=owner_id, pseudonym=" ", exam_year=2027)),
        ("foreign student", GeneratedArtifact(owner_id=other_owner_id, student_id=student_id, title="Test")),
        ("unknown status", GeneratedArtifact(owner_id=owner_id, title="Test", status="INVALID")),
    ]
    for label, row in cases:
        try:
            with session.begin_nested():
                session.add(row)
                session.flush()
        except IntegrityError:
            print(f"CONSTRAINT OK: {label}")
        else:
            raise RuntimeError(f"Constraint missing: {label}")

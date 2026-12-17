from uuid import uuid4

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.models import StudentProfile, User


@pytest.mark.parametrize("field,value", [
    ("target_percent", -1), ("target_percent", 101),
    ("exam_year", 1999), ("exam_year", 2201),
    ("lessons_per_week", -1), ("lessons_per_week", 15),
    ("study_minutes_per_week", -1), ("study_minutes_per_week", 10081),
    ("pseudonym", ""), ("pseudonym", "x" * 81),
])
def test_invalid_student_rejected(db_engine, field, value) -> None:
    with Session(db_engine) as session:
        owner = User(id=uuid4(), display_name="Test")
        session.add(owner)
        session.flush()
        student = StudentProfile(owner_id=owner.id, pseudonym="Test", exam_year=2027)
        setattr(student, field, value)
        session.add(student)
        with pytest.raises(IntegrityError):
            session.flush()
        session.rollback()


@pytest.mark.parametrize("target", [0, 100])
def test_percentage_endpoints_allowed(db_engine, target) -> None:
    with Session(db_engine) as session:
        owner = User(display_name="Test")
        session.add(owner)
        session.flush()
        session.add(StudentProfile(owner_id=owner.id, pseudonym="Test", exam_year=2027,
                                   target_percent=target))
        session.flush()
        session.rollback()

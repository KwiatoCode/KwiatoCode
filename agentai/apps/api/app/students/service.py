from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.models import StudentProfile, User
from app.students.schemas import StudentCreate, StudentPage, StudentRead


def ensure_active_owner(session: Session, owner: UUID) -> None:
    user = session.get(User, owner)
    if user is None or not user.is_active:
        raise HTTPException(403, "Lokalne konto korepetytora nie jest aktywne.")


def list_students(session: Session, owner: UUID, offset: int, limit: int) -> StudentPage:
    ensure_active_owner(session, owner)
    query = select(StudentProfile).where(StudentProfile.owner_id == owner)
    rows = session.scalars(query.order_by(StudentProfile.created_at.desc(), StudentProfile.id.desc())
                           .offset(offset).limit(limit)).all()
    total = session.scalar(select(func.count()).select_from(StudentProfile)
                           .where(StudentProfile.owner_id == owner)) or 0
    return StudentPage(items=[StudentRead.model_validate(row) for row in rows],
                       total=total, offset=offset, limit=limit)


def existing_result(row: StudentProfile | None, owner: UUID, data: StudentCreate) -> StudentRead:
    values = data.model_dump(exclude={"request_id"})
    if row is None or row.owner_id != owner or any(getattr(row, key) != val for key, val in values.items()):
        raise HTTPException(409, "Identyfikator zapisu jest już zajęty. Odśwież formularz.")
    return StudentRead.model_validate(row)


def create_student(session: Session, owner: UUID, data: StudentCreate) -> tuple[StudentRead, bool]:
    ensure_active_owner(session, owner)
    existing = session.get(StudentProfile, data.request_id)
    if existing is not None:
        return existing_result(existing, owner, data), False
    row = StudentProfile(id=data.request_id, owner_id=owner,
                         **data.model_dump(exclude={"request_id"}))
    session.add(row)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        return existing_result(session.get(StudentProfile, data.request_id), owner, data), False
    session.refresh(row)
    return StudentRead.model_validate(row), True

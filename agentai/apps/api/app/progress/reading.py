from datetime import datetime, timezone
from uuid import UUID
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.assessments.reading import read_row
from app.db.models import Assessment, StudentProfile
from app.progress.models import StudentProgress
from app.progress.summary import summarize
from app.students.schemas import StudentRead
from app.students.service import ensure_active_owner

WINDOW = 50

def progress(session: Session, owner: UUID, student_id: UUID, *, legacy_only: bool = False) -> StudentProgress:
    ensure_active_owner(session, owner)
    student = session.scalar(select(StudentProfile).where(StudentProfile.id == student_id, StudentProfile.owner_id == owner))
    if student is None:
        raise HTTPException(404, 'Nie znaleziono ucznia.')
    moment = datetime.now(timezone.utc)
    # One bounded snapshot; pagination in the UI cannot silently change its totals.
    query = select(Assessment).where(Assessment.owner_id == owner, Assessment.student_id == student_id)
    if legacy_only:
        # Old review plans only use evidence their versioned algorithm understands.
        query = query.where(Assessment.content["report"]["evaluator_version"].as_string() == "linear-answers-v1")
    query = query.order_by(Assessment.created_at.desc(), Assessment.id.desc()).limit(WINDOW + 1)
    rows = session.scalars(query).all()
    records = [read_row(row) for row in rows[:WINDOW]]
    # SQLite test timestamps lack timezone; PostgreSQL stores timezone-aware values.
    for record in records:
        if record.created_at.tzinfo is None:
            record.created_at = record.created_at.replace(tzinfo=timezone.utc)
    return StudentProgress(schema_version='student-progress-v1', generated_at=moment,
        window_limit=50, has_older_records=len(rows) > WINDOW,
        student=StudentRead.model_validate(student), assessments=records, skills=summarize(records))

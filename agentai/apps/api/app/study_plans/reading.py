from uuid import UUID
from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.db.models import StudentProfile, StudyPlan
from app.students.service import ensure_active_owner
from app.study_plans.algorithm import compose
from app.study_plans.inputs import PlanParameters
from app.study_plans.models import PlanPage, PlanRead, PlanStored
from app.validation.service import fingerprint

def owned_student(session: Session, owner: UUID, student: UUID) -> None:
    ensure_active_owner(session, owner)
    row = session.get(StudentProfile, student)
    if row is None or row.owner_id != owner:
        raise HTTPException(404, 'Nie znaleziono ucznia.')

def read_row(row: StudyPlan) -> PlanRead:
    try:
        data = PlanStored.model_validate(row.content)
        if data.request.request_id != row.id or data.request.student_id != row.student_id:
            raise ValueError('Identity mismatch')
        if fingerprint(data.request) != row.request_hash or fingerprint(data) != row.content_hash:
            raise ValueError('Changed plan record')
        params = PlanParameters.model_validate(data.request.model_dump(include={'start_date', 'weeks', 'minutes_per_week'}))
        expected = compose(params, data.plan.basis, data.plan.student_pseudonym)
        if fingerprint(expected) != fingerprint(data.plan):
            raise ValueError('Inconsistent proposal')
        return PlanRead(id=row.id, student_id=row.student_id, created_at=row.created_at, content=data.plan)
    except (ValidationError, ValueError, TypeError):
        raise HTTPException(503, 'Zapis planu wymaga sprawdzenia. Nie zmieniono danych.') from None

def history(session: Session, owner: UUID, student: UUID, offset: int) -> PlanPage:
    owned_student(session, owner, student)
    query = select(StudyPlan).where(StudyPlan.owner_id == owner, StudyPlan.student_id == student)
    total = session.scalar(select(func.count()).select_from(query.subquery())) or 0
    rows = session.scalars(query.order_by(StudyPlan.created_at.desc(), StudyPlan.id.desc()).offset(offset).limit(10))
    return PlanPage(items=[read_row(row) for row in rows], total=total, offset=offset, limit=10)

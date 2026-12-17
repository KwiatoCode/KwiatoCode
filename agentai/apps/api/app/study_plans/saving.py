from uuid import UUID
from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.db.models import StudyPlan
from app.progress.reading import progress
from app.students.service import ensure_active_owner
from app.study_plans.algorithm import compose
from app.study_plans.inputs import PlanCreate, PlanParameters
from app.study_plans.models import PlanBasis, PlanRead, PlanStored
from app.study_plans.reading import read_row
from app.validation.service import fingerprint

def repeated(row: StudyPlan | None, owner: UUID, data: PlanCreate) -> PlanRead:
    if row is None or row.owner_id != owner or row.request_hash != fingerprint(data):
        raise HTTPException(409, 'ID dotyczy innego zapisu. Sprawdź historię planów.')
    return read_row(row)

def save(session: Session, owner: UUID, data: PlanCreate) -> tuple[PlanRead, bool]:
    data = PlanCreate.model_validate(data.model_dump())
    ensure_active_owner(session, owner)
    existing = session.get(StudyPlan, data.request_id)
    if existing is not None:
        return repeated(existing, owner, data), False
    snapshot = progress(session, owner, data.student_id, legacy_only=True)
    moments = [a.created_at for a in snapshot.assessments]
    basis = PlanBasis(captured_at=snapshot.generated_at,
        assessment_ids=[a.id for a in snapshot.assessments], has_older_records=snapshot.has_older_records,
        oldest_at=min(moments) if moments else None, newest_at=max(moments) if moments else None,
        profile_minutes_per_week=snapshot.student.study_minutes_per_week, skills=snapshot.skills)
    parameters = PlanParameters.model_validate(data.model_dump(include={'start_date', 'weeks', 'minutes_per_week'}))
    content = PlanStored(request=data, plan=compose(parameters, basis, snapshot.student.pseudonym))
    row = StudyPlan(id=data.request_id, student_id=data.student_id, owner_id=owner,
        request_hash=fingerprint(data), content_hash=fingerprint(content), content=content.model_dump(mode='json'))
    session.add(row)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        return repeated(session.get(StudyPlan, data.request_id), owner, data), False
    session.refresh(row)
    return read_row(row), True

from uuid import UUID
from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.db.models import PlanSessionEvent, StudyPlan
from app.plan_progress.models import ChangeReceipt, PlanProgress, SessionChange, SessionState
from app.students.service import ensure_active_owner
from app.study_plans.reading import read_row
from app.validation.service import fingerprint

def owned_plan(session: Session, owner: UUID, ident: UUID, lock: bool = False) -> StudyPlan:
    ensure_active_owner(session, owner)
    query = select(StudyPlan).where(StudyPlan.id == ident, StudyPlan.owner_id == owner)
    if lock:
        query = query.with_for_update().execution_options(populate_existing=True)
    row = session.scalar(query)
    if row is None:
        raise HTTPException(404, 'Nie znaleziono planu.')
    read_row(row)  # Checks the immutable proposal before observing its sessions.
    return row

def change_from_row(row: PlanSessionEvent) -> SessionChange:
    data = SessionChange.model_validate(dict(request_id=row.id, session_number=row.session_number,
        expected_revision=row.revision-1, status=row.status, confirmed=True))
    if fingerprint(data) != row.request_hash:
        raise ValueError('Changed event')
    return data

def snapshot(session: Session, plan: StudyPlan) -> PlanProgress:
    proposal = read_row(plan)
    try:
        latest = select(func.max(PlanSessionEvent.revision)).where(PlanSessionEvent.plan_id == plan.id).group_by(PlanSessionEvent.session_number)
        rows = session.scalars(select(PlanSessionEvent).where(PlanSessionEvent.plan_id == plan.id,
            PlanSessionEvent.revision.in_(latest))).all()
        states: dict[int, SessionState] = {}
        for row in rows:
            data = change_from_row(row)
            if row.session_number > len(proposal.content.sessions) or row.created_at is None:
                raise ValueError('Unknown session or missing timestamp')
            states[row.session_number] = SessionState(number=row.session_number, status=data.status,
                revision=row.revision, marked_at=row.created_at)
        return PlanProgress(schema_version='plan-progress-v1', plan_id=plan.id, student_id=plan.student_id,
            revision=max((s.revision for s in states.values()), default=0),
            sessions=[states.get(s.number, SessionState(number=s.number, status='PLANNED', revision=0, marked_at=None)) for s in proposal.content.sessions])
    except (ValidationError, ValueError, TypeError):
        raise HTTPException(503, 'Nie potwierdzono odczytu realizacji. Nie zmieniono planu.') from None

def receipt(session: Session, plan: StudyPlan, row: PlanSessionEvent) -> ChangeReceipt:
    try:
        data = change_from_row(row)
        return ChangeReceipt(request_id=row.id, session_number=data.session_number, status=data.status,
            revision=row.revision, recorded_at=row.created_at, progress=snapshot(session, plan))
    except (ValidationError, ValueError, TypeError):
        raise HTTPException(503, 'Zapis oznaczenia wymaga sprawdzenia.') from None

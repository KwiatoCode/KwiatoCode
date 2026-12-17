from uuid import UUID
from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.db.models import PlanSessionEvent, StudyPlan
from app.plan_progress.models import ChangeReceipt, SessionChange
from app.plan_progress.reading import owned_plan, receipt, snapshot
from app.validation.service import fingerprint

CONFLICT = 'Stan planu lub ID zapisu się zmienił. Odczytaj aktualne statusy przed kolejną decyzją.'

def repeated(session: Session, plan: StudyPlan, row: PlanSessionEvent | None, data: SessionChange) -> ChangeReceipt:
    if row is None or row.plan_id != plan.id or row.request_hash != fingerprint(data):
        raise HTTPException(409, CONFLICT)
    return receipt(session, plan, row)

def save(session: Session, owner: UUID, ident: UUID, data: SessionChange) -> tuple[ChangeReceipt, bool]:
    data = SessionChange.model_validate(data.model_dump())
    plan = owned_plan(session, owner, ident, lock=True)
    existing = session.get(PlanSessionEvent, data.request_id)
    if existing is not None:
        return repeated(session, plan, existing, data), False
    current = snapshot(session, plan)
    if data.session_number > len(current.sessions):
        raise HTTPException(422, 'Ta sesja nie występuje w planie.')
    if data.expected_revision != current.revision:
        # A concurrent identical request may have committed after the first lookup.
        return repeated(session, plan, session.get(PlanSessionEvent, data.request_id), data), False
    if current.sessions[data.session_number-1].status == data.status:
        raise HTTPException(409, 'Ten status jest już zapisany. Odczytaj aktualny stan.')
    event = PlanSessionEvent(id=data.request_id, plan_id=ident, session_number=data.session_number,
        revision=current.revision+1, status=data.status, request_hash=fingerprint(data))
    session.add(event)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        plan = owned_plan(session, owner, ident)
        return repeated(session, plan, session.get(PlanSessionEvent, data.request_id), data), False
    session.refresh(event)
    return receipt(session, plan, event), True

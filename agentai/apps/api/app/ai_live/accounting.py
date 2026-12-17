from datetime import UTC, datetime
from uuid import UUID
from zoneinfo import ZoneInfo
from fastapi import HTTPException
from sqlalchemy import case, func, or_, select
from sqlalchemy.orm import Session
from app.db.models.ai_call import AICall
from app.db.models.user import User
from app.ai_live.models import CallView
WARSAW = ZoneInfo('Europe/Warsaw')

def lock_owner(session: Session, owner: UUID) -> None:
    row = session.scalar(select(User).where(User.id == owner).with_for_update())
    if row is None or not row.is_active:
        raise HTTPException(403, 'Konto jest nieaktywne.')

def view(row: AICall) -> CallView:
    if row.difficulty == "CK":
        raise HTTPException(404, "Wskazówki CKE są dostępne przy przydzielonym zestawie.")
    return CallView.model_validate({'request_id': row.id, 'model': row.model, 'difficulty': row.difficulty, 'state': row.state, 'created_at': row.created_at, 'reserved_grosz': row.reserved_grosz, 'counted_grosz': row.counted_grosz, 'input_tokens': row.input_tokens, 'output_tokens': row.output_tokens, 'error_code': row.error_code, 'result': row.result})

def totals(session: Session, owner: UUID, now: datetime | None=None) -> tuple[int, int, int]:
    local = (now or datetime.now(UTC)).astimezone(WARSAW)
    day = local.replace(hour=0, minute=0, second=0, microsecond=0).astimezone(UTC)
    month = local.replace(day=1, hour=0, minute=0, second=0, microsecond=0).astimezone(UTC)
    # Pending/unknown amounts carry across day and month boundaries.
    unresolved = AICall.state.in_(['PENDING', 'UNKNOWN', 'OVERRUN'])
    row = session.execute(select(func.coalesce(func.sum(case((or_(AICall.created_at >= day, unresolved), AICall.counted_grosz), else_=0)), 0), func.coalesce(func.sum(case((or_(AICall.created_at >= month, unresolved), AICall.counted_grosz), else_=0)), 0), func.coalesce(func.sum(case((unresolved, AICall.counted_grosz), else_=0)), 0)).where(AICall.owner_id == owner)).one()
    # New tutor calls share the owner's existing hard limits; historical calls are unchanged.
    from app.tutoring.models import TutorCall
    pending = TutorCall.state.in_(['PENDING', 'UNKNOWN', 'OVERRUN'])
    tutor = session.execute(select(func.coalesce(func.sum(case((or_(TutorCall.created_at >= day, pending), TutorCall.counted_grosz), else_=0)), 0), func.coalesce(func.sum(case((or_(TutorCall.created_at >= month, pending), TutorCall.counted_grosz), else_=0)), 0), func.coalesce(func.sum(case((pending, TutorCall.counted_grosz), else_=0)), 0)).where(TutorCall.owner_id == owner)).one()
    return (int(row[0]) + int(tutor[0]), int(row[1]) + int(tutor[1]), int(row[2]) + int(tutor[2]))

def recent(session: Session, owner: UUID) -> list[CallView]:
    rows = session.scalars(select(AICall).where(AICall.owner_id == owner, AICall.difficulty != "CK").order_by(AICall.created_at.desc(), AICall.id.desc()).limit(10))
    return [view(row) for row in rows]


def lock_internet_budget(session: Session) -> None:
    from app.auth.config import internet_mode
    from app.auth.models import LoginGuard
    if internet_mode():
        if session.scalar(select(LoginGuard).where(LoginGuard.key == 'global').with_for_update()) is None:
            raise HTTPException(503, 'Globalna blokada budżetu jest niedostępna.')


def global_totals(session: Session) -> tuple[int, int]:
    """All owners and both ledgers; used only for authorizing Internet expenses."""
    from app.tutoring.models import TutorCall
    local = datetime.now(UTC).astimezone(WARSAW)
    day = local.replace(hour=0, minute=0, second=0, microsecond=0).astimezone(UTC)
    month = local.replace(day=1, hour=0, minute=0, second=0, microsecond=0).astimezone(UTC)
    amounts = [0, 0]
    for model in (AICall, TutorCall):
        unresolved = model.state.in_(['PENDING', 'UNKNOWN', 'OVERRUN'])
        row = session.execute(select(func.coalesce(func.sum(case((or_(model.created_at >= day, unresolved), model.counted_grosz), else_=0)), 0), func.coalesce(func.sum(case((or_(model.created_at >= month, unresolved), model.counted_grosz), else_=0)), 0))).one()
        amounts[0] += int(row[0])
        amounts[1] += int(row[1])
    return amounts[0], amounts[1]

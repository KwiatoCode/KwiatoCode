from typing import Annotated
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.ai_live.reservation import or_pending
from app.db.models.ai_call import AICall
from app.ai_live.accounting import recent, totals
from app.ai_live.config import read_key, read_live_policy
from app.ai_live.execution import run_trial
from app.ai_live.models import CallView, LiveStatus, TrialRequest
from app.db.engine import database_session
from app.auth.access import require_tutor
from app.students.service import ensure_active_owner
router = APIRouter(prefix='/ai/live', tags=['AI — jawna, płatna próba'])
Owner = Annotated[UUID, Depends(require_tutor)]
Database = Annotated[Session, Depends(database_session)]

def response_headers(request: Request, response: Response) -> None:
    if request.url.query:
        raise HTTPException(400, 'Nie przyjmujemy parametrów w adresie.')
    response.headers['Cache-Control'] = 'no-store'
    response.headers['X-AgentAI-Service'] = 'agentai-api'

@router.get('/status', response_model=LiveStatus)
def status(request: Request, response: Response, owner: Owner, session: Database) -> LiveStatus:
    response_headers(request, response)
    ensure_active_owner(session, owner)
    policy = read_live_policy()
    present = True
    try:
        read_key()
    except HTTPException:
        present = False
    day, month, unresolved = totals(session, owner)
    amount = policy.reserve()
    available = amount <= policy.operation_limit_grosz and day + amount <= policy.day_limit_grosz and (month + amount <= policy.month_limit_grosz)
    blocked = session.scalar(select(AICall.id).where(AICall.owner_id == owner, or_pending()).limit(1)) is not None
    ready = policy.enabled and present and available and (not blocked)
    reason = 'AI wyłączone' if not policy.enabled else 'Brak klucza' if not present else 'Brak budżetu' if not available else 'Próba trwa lub przekroczono założenia kosztu' if blocked else 'Konfiguracja gotowa do nowej próby; odczyt ustawień nie testuje klucza'
    return LiveStatus(settings=policy, policy_hash=policy.digest(), key_present=present, ready_for_trial=ready, reason=reason, reservation_grosz=amount, day_counted_grosz=day, month_counted_grosz=month, unresolved_grosz=unresolved, calls=recent(session, owner))

@router.post('/trial', response_model=CallView)
def trial(data: TrialRequest, request: Request, response: Response, owner: Owner, session: Database) -> CallView:
    response_headers(request, response)
    return run_trial(session, owner, data)

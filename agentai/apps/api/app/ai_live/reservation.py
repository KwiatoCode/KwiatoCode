from datetime import UTC, datetime, timedelta
from hashlib import sha256
from uuid import UUID
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.sql.elements import ColumnElement
from sqlalchemy.orm import Session
from app.ai_live.accounting import lock_owner, totals, view, lock_internet_budget, global_totals
from app.auth.config import internet_mode
from app.ai_live.config import LivePolicy, read_key, read_live_policy
from app.ai_live.models import CallView, TrialRequest
from app.ai_live.wire import payload
from app.ai_live.prompt import PROMPT_VERSION
from app.db.models.ai_call import AICall

def reserve(session: Session, owner: UUID, data: TrialRequest) -> tuple[CallView | None, LivePolicy | None, str | None, bytes | None]:
    fingerprint = sha256(data.model_dump_json().encode()).hexdigest()
    lock_internet_budget(session)
    lock_owner(session, owner)
    previous = session.get(AICall, data.request_id)
    if previous is not None:
        if previous.owner_id != owner or previous.request_hash != fingerprint:
            raise HTTPException(409, 'Identyfikator jest związany z inną próbą.')
        result = view(previous)
        session.rollback()
        return (result, None, None, None)
    policy = read_live_policy()
    if not policy.enabled:
        raise HTTPException(409, 'AI jest wyłączone. Szablony działają bez zmian.')
    if policy.digest() != data.policy_hash:
        raise HTTPException(409, 'Konfiguracja zmieniła się; odśwież ją przed próbą.')
    key = read_key()
    body = payload(policy, data)
    amount = policy.reserve()
    day, month, _ = totals(session, owner)
    if internet_mode():
        day, month = global_totals(session)
    active = session.scalar(select(AICall.id).where(AICall.owner_id == owner, or_pending()).limit(1))
    if active:
        raise HTTPException(409, 'Poprzednia próba trwa lub wymaga sprawdzenia rejestru.')
    if amount > policy.operation_limit_grosz or day + amount > policy.day_limit_grosz or month + amount > policy.month_limit_grosz:
        raise HTTPException(429, 'Brak budżetu na rezerwację. Nie wysłano zapytania do AI.')
    assert policy.model is not None
    session.add(AICall(id=data.request_id, owner_id=owner, request_hash=fingerprint, model=policy.model, difficulty=data.difficulty, state='PENDING', reserved_grosz=amount, counted_grosz=amount, policy_snapshot={**policy.model_dump(), 'prompt_version': PROMPT_VERSION, 'payload_sha256': sha256(body).hexdigest()}, created_at=datetime.now(UTC)))
    # Durable reservation before any possible billable network activity.
    session.commit()
    return (None, policy, key, body)

def or_pending() -> ColumnElement[bool]:
    return (AICall.state == 'OVERRUN') | (AICall.state == 'PENDING') & (AICall.created_at >= datetime.now(UTC) - timedelta(minutes=5))

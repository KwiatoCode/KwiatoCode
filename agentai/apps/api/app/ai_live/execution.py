from datetime import UTC, datetime
from uuid import UUID
from sqlalchemy.orm import Session
from app.ai_live.accounting import view
from app.ai_live.config import LivePolicy
from app.ai_live.mathematics import check_equation
from app.ai_live.models import CallView, TrialRequest, TrialResult
from app.ai_live.reservation import reserve
from app.ai_live.transport import send_response
from app.ai_live.wire import decode_reply, extract_equation
from app.db.models.ai_call import AICall

def run_trial(session: Session, owner: UUID, request: TrialRequest) -> CallView:
    previous, policy, key, body = reserve(session, owner, request)
    if previous is not None:
        return previous
    assert policy is not None and key is not None and (body is not None)
    counts: tuple[int, int] | None = None
    result: TrialResult | None = None
    state, code = ('UNKNOWN', 'PROVIDER_UNCONFIRMED')
    try:
        reply = send_response(key, body, policy.timeout_seconds)
        data, counts = decode_reply(reply)
        if reply.http_status != 200:
            state, code = ('UNKNOWN', f'PROVIDER_HTTP_{reply.http_status}')
        elif counts is None:
            state, code = ('UNKNOWN', 'MISSING_USAGE')
        else:
            try:
                result = check_equation(extract_equation(data), request.difficulty)
                state, code = ('COMPLETE', '')
            except (ValueError, TypeError, KeyError, RecursionError):
                state, code = ('FAILED', 'INVALID_OR_REFUSED_OUTPUT')
    # An uncertain response can still be billed: retain reservation, never retry.
    except Exception:
        state, code = ('UNKNOWN', 'PROVIDER_UNCONFIRMED')
    return finalize(session, request.request_id, policy, counts, state, code, result)

def finalize(session: Session, call_id: UUID, policy: LivePolicy, counts: tuple[int, int] | None, state: str, code: str, result: TrialResult | None) -> CallView:
    row = session.get(AICall, call_id)
    if row is None:
        raise RuntimeError('Missing durable reservation')
    row.finished_at = datetime.now(UTC)
    row.state, row.error_code = (state, code or None)
    if counts is not None:
        row.input_tokens, row.output_tokens = counts
        actual = policy.price(*counts)
        row.counted_grosz = actual
        if actual > row.reserved_grosz or counts[0] > 16384 or counts[1] > policy.max_output_tokens:
            row.state, row.error_code = ('OVERRUN', 'COST_ASSUMPTION_EXCEEDED')
            row.counted_grosz = max(actual, row.reserved_grosz)
    row.result = result.model_dump() if result is not None else None
    session.commit()
    session.refresh(row)
    return view(row)

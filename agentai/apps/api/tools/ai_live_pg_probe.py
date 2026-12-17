"""Real PostgreSQL transactions with fake transport and a dedicated synthetic owner."""
import json
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from time import sleep
from uuid import uuid4
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session
from app.ai_live import execution
from fastapi import HTTPException
from app.ai_live.config import LivePolicy
from app.ai_live.models import TrialRequest
from app.ai_live.wire import ProviderReply
from app.db.engine import get_engine
from app.db.models import AICall, User

def main() -> None:
    engine = get_engine()
    owner = uuid4()
    calls: list[int] = []
    policy = LivePolicy(enabled=True, model='test-model', input_grosz_per_million=200, output_grosz_per_million=800, operation_limit_grosz=10, day_limit_grosz=100, month_limit_grosz=300)
    data = TrialRequest(request_id=uuid4(), difficulty='P1', policy_hash=policy.digest(), confirm_paid=True)
    equation = {'a': 3, 'b': 3, 'c': 33, 'answer_numerator': 10, 'answer_denominator': 1}
    response = {'status': 'completed', 'usage': {'input_tokens': 100, 'output_tokens': 40}, 'output': [{'type': 'message', 'content': [{'type': 'output_text', 'text': json.dumps(equation)}]}]}

    def fake_send(_key: str, _body: bytes, _timeout: int) -> ProviderReply:
        with Session(engine) as session:
            row = session.scalar(select(AICall).where(AICall.owner_id == owner, AICall.state == 'PENDING').limit(1))
            assert row is not None and row.state == 'PENDING' and (row.counted_grosz == policy.reserve())
        calls.append(1)
        sleep(0.3)
        return ProviderReply(json.dumps(response).encode(), 200)

    def execute(trial: TrialRequest = data) -> str:
        with Session(engine) as session:
            return execution.run_trial(session, owner, trial).state
    saved = {k: os.environ.get(k) for k in ('AGENTAI_AI_LIVE_FILE', 'AGENTAI_OPENAI_KEY_FILE')}
    sender = execution.send_response
    owner_created = False
    try:
        with Session(engine) as session:
            session.add(User(id=owner, display_name='TEST-12B-local'))
            session.commit()
            owner_created = True
        with TemporaryDirectory() as folder:
            path = Path(folder)
            (path / 'policy').write_text(policy.model_dump_json())
            (path / 'key').write_text('sk-' + 'X' * 40)
            os.environ['AGENTAI_AI_LIVE_FILE'] = str(path / 'policy')
            os.environ['AGENTAI_OPENAI_KEY_FILE'] = str(path / 'key')
            execution.send_response = fake_send
            with ThreadPoolExecutor(max_workers=2) as pool:
                states = list(pool.map(lambda _x: execute(), range(2)))
            assert 'COMPLETE' in states and len(calls) == 1
            assert execute() == 'COMPLETE' and len(calls) == 1
            policy = policy.model_copy(update={'operation_limit_grosz': 5, 'day_limit_grosz': 5, 'month_limit_grosz': 5})
            (path / 'policy').write_text(policy.model_dump_json())
            def competing(_index: int) -> str:
                trial = TrialRequest(request_id=uuid4(), difficulty='P1', policy_hash=policy.digest(), confirm_paid=True)
                try:
                    return execute(trial)
                except HTTPException as error:
                    assert error.status_code in (409, 429)
                    return 'BLOCKED'
            with ThreadPoolExecutor(max_workers=2) as pool:
                outcomes = list(pool.map(competing, range(2)))
            assert sorted(outcomes) == ['BLOCKED', 'COMPLETE'] and len(calls) == 2

        with Session(engine) as session:
            assert session.scalar(select(func.count()).select_from(AICall).where(AICall.owner_id == owner)) == 2
        print('AI PG OK: rezerwacja przed transportem, rownolegle proby, idempotencja i blokada budzetu przy roznych ID. Tylko transport ZASTEPCZY.')
    finally:
        execution.send_response = sender
        for key, value in saved.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        if owner_created:
            with Session(engine) as session:
                session.execute(delete(AICall).where(AICall.owner_id == owner))
                session.execute(delete(User).where(User.id == owner))
                session.commit()
        print('AI PG SPRZATANIE: tylko wlasny syntetyczny wlasciciel i jego proba. Rzeczywiste koszty nienaruszone.')
if __name__ == '__main__':
    main()

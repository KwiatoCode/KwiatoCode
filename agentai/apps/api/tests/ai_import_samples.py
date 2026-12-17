from datetime import UTC, datetime
from uuid import uuid4
from app.ai_live.mathematics import check_equation
from app.ai_live.models import Equation
from app.db.models.ai_call import AICall
from app.local_access import LOCAL_OWNER_ID

def source(session, a=3, b=3, c=33, numerator=10, denominator=1, owner=LOCAL_OWNER_ID, **updates):
    item = Equation(a=a, b=b, c=c, answer_numerator=numerator, answer_denominator=denominator)
    difficulty = 'P0' if a == 1 else 'P1'
    row = AICall(id=uuid4(), owner_id=owner, request_hash='a' * 64, model='test-model', difficulty=difficulty, state='COMPLETE', reserved_grosz=4, counted_grosz=1, input_tokens=185, output_tokens=27, finished_at=datetime.now(UTC), error_code=None, result=check_equation(item, difficulty).model_dump(), policy_snapshot={'prompt_version': 'linear-trial-v2'})
    for key, value in updates.items():
        setattr(row, key, value)
    session.add(row)
    session.commit()
    session.refresh(row)
    return row

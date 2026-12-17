"""Synthetic zero-cost ledger fixtures for a local integration test, never AI calls."""
from copy import deepcopy
from datetime import UTC, datetime
from uuid import UUID
from sqlalchemy.orm import Session
from app.ai_live.mathematics import check_equation
from app.ai_live.models import Equation
from app.db.models import AICall, GeneratedArtifact
from app.ai_materials.source import material_id
from tools.student_http import check
MODEL = 'TEST-E12D-NO-PROVIDER'

def add_source(session: Session, owner: UUID, ident: UUID, correct: bool) -> dict[str, object]:
    item = Equation(a=2, b=1, c=2, answer_numerator=1 if correct else 7, answer_denominator=2)
    row = AICall(id=ident, owner_id=owner, request_hash='d' * 64, model=MODEL, difficulty='P1', state='COMPLETE', reserved_grosz=0, counted_grosz=0, input_tokens=0, output_tokens=0, finished_at=datetime.now(UTC), result=check_equation(item, 'P1').model_dump(), policy_snapshot={'synthetic': True, 'provider_called': False})
    session.add(row)
    session.commit()
    session.refresh(row)
    return snapshot(row)

def snapshot(row: AICall) -> dict[str, object]:
    return {col.name: deepcopy(getattr(row, col.name)) for col in row.__table__.columns}

def cleanup(session: Session, owner: UUID, call_id: UUID) -> None:
    artifact = session.get(GeneratedArtifact, material_id(owner, call_id))
    row = session.get(AICall, call_id)
    if artifact is not None:
        check(artifact.owner_id == owner and row is not None and (row.model == MODEL), 'Unrelated material; refusing cleanup')
        check(artifact.content['worksheet']['questions'][0]['source_refs'] == [f'ai-call:{call_id}'], 'Unexpected source; refusing cleanup')
        session.delete(artifact)
    if row is not None:
        check(row.owner_id == owner and row.model == MODEL, 'Unrelated ledger row; refusing cleanup')
        session.delete(row)
    session.commit()

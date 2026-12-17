from uuid import UUID
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.ai_materials.source import material_id, verified_equation
from app.ai_materials.worksheet import compile_worksheet
from app.db.models import GeneratedArtifact
from app.db.models.ai_call import AICall
from app.materials.reading import read_row
from app.materials.saving import repeated
from app.materials.schemas import MaterialContent, MaterialCreate, MaterialRead
from app.students.service import ensure_active_owner
from app.validation.service import validate_worksheet


def import_trial(session: Session, owner: UUID, call_id: UUID) -> tuple[MaterialRead, bool]:
    ensure_active_owner(session, owner)
    # Serialise imports of this source. No cost fields or trial states are updated.
    row = session.scalar(select(AICall).where(AICall.id == call_id,
        AICall.owner_id == owner).with_for_update())
    if row is None:
        raise HTTPException(404, "Nie znaleziono próby AI.")
    try:
        worksheet = compile_worksheet(verified_equation(row), call_id)
    except (ValueError, TypeError):
        raise HTTPException(409, "Próba nie ma spójnej, poprawnej odpowiedzi. Import zablokowany.") from None
    report = validate_worksheet(worksheet)
    if report.status != "VERIFIED":
        raise HTTPException(409, "Lokalne rozwiązanie nie przeszło wszystkich kontroli.")
    ident = material_id(owner, call_id)
    data = MaterialCreate(request_id=ident, title=f"Równanie AI — {row.difficulty} — {str(call_id)[:8]}", worksheet=worksheet)
    existing = session.get(GeneratedArtifact, ident)
    if existing is not None:
        result = repeated(existing, owner, data)
        session.rollback()
        return result, False
    content = MaterialContent(schema_version="material-v1", worksheet=worksheet, report=report)
    artifact = GeneratedArtifact(id=ident, owner_id=owner, student_id=None, title=data.title,
                                 status="DRAFT", content=content.model_dump(mode="json"))
    session.add(artifact)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        return repeated(session.get(GeneratedArtifact, ident), owner, data), False
    session.refresh(artifact)
    return read_row(artifact), True

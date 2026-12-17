from uuid import UUID
from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.db.models import GeneratedArtifact
from app.materials.reading import read_row
from app.materials.schemas import MaterialContent, MaterialCreate, MaterialRead
from app.students.service import ensure_active_owner
from app.validation.service import fingerprint, validate_worksheet


def repeated(row: GeneratedArtifact | None, owner: UUID, data: MaterialCreate) -> MaterialRead:
    if row is None or row.owner_id != owner or row.title != data.title:
        raise HTTPException(409, "Identyfikator zapisu jest zajęty. Sprawdź bibliotekę materiałów.")
    result = read_row(row)
    if fingerprint(result.content.worksheet) != fingerprint(data.worksheet):
        raise HTTPException(409, "Ten identyfikator dotyczy innej treści. Nie zmieniono materiału.")
    return result


def save_material(session: Session, owner: UUID, data: MaterialCreate) -> tuple[MaterialRead, bool]:
    if data.worksheet.provider not in {"mock", "curriculum", "exam"}:
        raise HTTPException(409, "Równanie AI zapisz przez import z rejestru prób, nie przez edytor.")
    ensure_active_owner(session, owner)
    existing = session.get(GeneratedArtifact, data.request_id)
    if existing is not None:
        return repeated(existing, owner, data), False
    # Report is computed here, never accepted as a client-supplied assertion.
    content = MaterialContent(schema_version="material-v1", worksheet=data.worksheet,
                              report=validate_worksheet(data.worksheet))
    row = GeneratedArtifact(id=data.request_id, owner_id=owner, student_id=None,
                            title=data.title, status="DRAFT", content=content.model_dump(mode="json"))
    session.add(row)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        return repeated(session.get(GeneratedArtifact, data.request_id), owner, data), False
    session.refresh(row)
    return read_row(row), True

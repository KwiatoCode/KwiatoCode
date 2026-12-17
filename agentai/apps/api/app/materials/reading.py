from uuid import UUID
from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy import func, select, or_
from sqlalchemy.orm import Session
from app.db.models import GeneratedArtifact
from app.materials.approval_integrity import assert_approval
from app.materials.schemas import MaterialContent, MaterialPage, MaterialRead, MaterialSummary
from app.students.service import ensure_active_owner
from app.validation.service import fingerprint, validate_worksheet


def read_row(row: GeneratedArtifact) -> MaterialRead:
    if row.content.get("schema_version") in {"cke-bank-set-v1", "cke-assignment-v1"}:
        raise HTTPException(404, "Ten zestaw otworzysz w banku CKE.")
    try:
        if row.status not in ("DRAFT", "READY"):
            raise ValueError("Unsupported material state")
        content = MaterialContent.model_validate(row.content)
        # Do not present forged/stale stored verification as a valid report.
        expected = validate_worksheet(content.worksheet)
        if fingerprint(expected) != fingerprint(content.report):
            raise ValueError("Stored report mismatch")
        assert_approval(row.id, row.title, row.status, content)
        return MaterialRead(id=row.id, title=row.title, status="READY" if row.status == "READY" else "DRAFT",
            created_at=row.created_at, validation_status=content.report.status,
            question_count=len(content.worksheet.questions), content=content)
    except (ValidationError, ValueError):
        raise HTTPException(503, "Zapisany materiał wymaga sprawdzenia formatu. Nie zmieniono danych.") from None


def read_material(session: Session, owner: UUID, material_id: UUID) -> MaterialRead:
    ensure_active_owner(session, owner)
    row = session.scalar(select(GeneratedArtifact).where(
        GeneratedArtifact.id == material_id, GeneratedArtifact.owner_id == owner))
    if row is None:
        raise HTTPException(404, "Nie znaleziono materiału.")
    return read_row(row)


def list_materials(session: Session, owner: UUID, offset: int, limit: int) -> MaterialPage:
    ensure_active_owner(session, owner)
    not_bank = or_(GeneratedArtifact.content["schema_version"].as_string().is_(None),
                   GeneratedArtifact.content["schema_version"].as_string().not_in(["cke-bank-set-v1", "cke-assignment-v1"]))
    query = select(GeneratedArtifact).where(GeneratedArtifact.owner_id == owner, not_bank)
    rows = session.scalars(query.order_by(GeneratedArtifact.created_at.desc(),
        GeneratedArtifact.id.desc()).offset(offset).limit(limit)).all()
    items = [MaterialSummary.model_validate(read_row(row).model_dump(exclude={"content"})) for row in rows]
    total = session.scalar(select(func.count()).select_from(GeneratedArtifact)
        .where(GeneratedArtifact.owner_id == owner, not_bank)) or 0
    return MaterialPage(items=items, total=total, offset=offset, limit=limit)

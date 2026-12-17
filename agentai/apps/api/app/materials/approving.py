from datetime import datetime, timezone
from uuid import UUID
from fastapi import HTTPException
from sqlalchemy import select, update
from sqlalchemy.orm import Session
from app.db.models import GeneratedArtifact
from app.materials.approval_integrity import review_hash
from app.materials.approval_models import ApprovalRecord, ApprovalRequest
from app.materials.reading import read_material, read_row
from app.materials.schemas import MaterialRead
from app.students.service import ensure_active_owner


def approve_material(session: Session, owner: UUID, ident: UUID, data: ApprovalRequest) -> MaterialRead:
    data = ApprovalRequest.model_validate(data.model_dump())
    ensure_active_owner(session, owner)
    row = session.scalar(select(GeneratedArtifact).where(
        GeneratedArtifact.id == ident, GeneratedArtifact.owner_id == owner))
    if row is None:
        raise HTTPException(404, "Nie znaleziono materiału.")
    # read_row independently recalculates the mathematical report.
    material = read_row(row)
    if review_hash(material) != data.expected_hash:
        raise HTTPException(409, "Treść lub raport zmieniły się. Otwórz materiał ponownie.")
    if material.validation_status != "VERIFIED":
        raise HTTPException(409, "Najpierw popraw błędy i zadania wymagające przeglądu.")
    if material.status == "READY":
        return material  # Retry never changes the first decision or its time.
    content = material.content.model_copy(update={"approval": ApprovalRecord(
        schema_version="approval-v1", status="APPROVED", reviewer="LOCAL_TUTOR",
        approved_at=datetime.now(timezone.utc), content_hash=data.expected_hash)})
    # Compare-and-swap: a concurrent request cannot overwrite another decision.
    changed = session.scalar(update(GeneratedArtifact).where(
        GeneratedArtifact.id == ident, GeneratedArtifact.owner_id == owner,
        GeneratedArtifact.status == "DRAFT", GeneratedArtifact.title == row.title,
        GeneratedArtifact.content == row.content,
    ).values(status="READY", content=content.model_dump(mode="json"))
        .returning(GeneratedArtifact.id).execution_options(synchronize_session=False))
    session.commit()
    session.expire_all()
    result = read_material(session, owner, ident)
    if changed is None and (result.status != "READY" or review_hash(result) != data.expected_hash):
        raise HTTPException(409, "Materiał zmienił się podczas zatwierdzania. Otwórz go ponownie.")
    return result

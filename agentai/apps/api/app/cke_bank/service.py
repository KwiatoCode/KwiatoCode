"""Owner-scoped immutable sets in the existing artifact store. No migration."""
from datetime import datetime, timezone
from hashlib import sha256
import json
from uuid import UUID
from fastapi import HTTPException
from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.db.models import GeneratedArtifact
from app.cke_bank.catalog import catalog
from app.cke_bank.models import Content, CreateSet, Decision, SetRead, Snapshot
from app.materials.approval_models import ApprovalRequest
from app.students.service import ensure_active_owner

SCHEMA = "cke-bank-set-v1"


def set_hash(ident: UUID, title: str, snapshot: Snapshot) -> str:
    raw = json.dumps({"id": str(ident), "title": title, "snapshot": snapshot.model_dump(mode="json")},
                     sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()
    return sha256(raw).hexdigest()


def read_row(row: GeneratedArtifact) -> SetRead:
    if row.content.get("schema_version") != SCHEMA:
        raise HTTPException(404, "Nie znaleziono zestawu banku.")
    try:
        content = Content.model_validate_json(json.dumps(row.content))
        digest = set_hash(row.id, row.title, content.snapshot)
        if row.status not in {"DRAFT", "READY"}:
            raise ValueError("Invalid state")
        if (row.status == "READY") != (content.approval is not None):
            raise ValueError("Invalid decision")
        if content.approval is not None and content.approval.content_hash != digest:
            raise ValueError("Stale approval")
        return SetRead(id=row.id, title=row.title, status="READY" if row.status == "READY" else "DRAFT",
                       created_at=row.created_at, review_hash=digest, content=content)
    except ValueError:
        raise HTTPException(503, "Zestaw wymaga sprawdzenia integralności.") from None


def get_set(session: Session, owner: UUID, ident: UUID) -> SetRead:
    ensure_active_owner(session, owner)
    row = session.scalar(select(GeneratedArtifact).where(GeneratedArtifact.owner_id == owner,
                                                         GeneratedArtifact.id == ident))
    if row is None:
        raise HTTPException(404, "Nie znaleziono zestawu.")
    return read_row(row)


def list_sets(session: Session, owner: UUID, offset: int) -> dict[str, object]:
    ensure_active_owner(session, owner)
    conditions = (GeneratedArtifact.owner_id == owner,
                  GeneratedArtifact.content["schema_version"].as_string() == SCHEMA)
    rows = session.scalars(select(GeneratedArtifact).where(*conditions).order_by(
        GeneratedArtifact.created_at.desc(), GeneratedArtifact.id.desc()).offset(offset).limit(10)).all()
    return {"items": [read_row(row).model_dump(mode="json", exclude={"content"}) | {
        "task_count": len(read_row(row).content.snapshot.tasks)} for row in rows],
        "total": session.scalar(select(func.count()).select_from(GeneratedArtifact).where(*conditions)) or 0,
        "offset": offset, "limit": 10}


def create_set(session: Session, owner: UUID, data: CreateSet) -> tuple[SetRead, bool]:
    ensure_active_owner(session, owner)
    existing = session.get(GeneratedArtifact, data.request_id)
    if existing is not None:
        if existing.owner_id != owner or existing.content.get("schema_version") != SCHEMA:
            raise HTTPException(409, "Identyfikator zapisu jest zajęty.")
        result = read_row(existing)
        if (result.title != data.title or result.content.snapshot.catalog_hash != data.catalog_hash
                or [t.id for t in result.content.snapshot.tasks] != data.task_ids):
            raise HTTPException(409, "Identyfikator dotyczy innego zestawu.")
        return result, False
    source, digest = catalog()
    if digest != data.catalog_hash:
        raise HTTPException(409, "Katalog zmienił się. Odśwież bank i sprawdź wybór.")
    tasks = {t.id: t for t in source.tasks}
    if any(ident not in tasks for ident in data.task_ids):
        raise HTTPException(422, "Nie znaleziono wszystkich zadań.")
    chosen = [tasks[ident] for ident in data.task_ids]
    # Parent tasks and subparts overlap; do not silently double-count them.
    for i, task in enumerate(chosen):
        if any(other.document_id == task.document_id and
               (other.number.startswith(task.number + ".") or task.number.startswith(other.number + "."))
               for other in chosen[i + 1:]):
            raise HTTPException(422, "Wybierz zadanie główne albo jego podpunkty, nie oba naraz.")
    hashes = {t.document_id for t in chosen} | {r for t in chosen for r in t.rules}
    snapshot = Snapshot(catalog_hash=digest, tasks=chosen,
                        documents=[d for d in source.documents if d.id in hashes])
    row = GeneratedArtifact(id=data.request_id, owner_id=owner, student_id=None, title=data.title,
                            status="DRAFT", content=Content(snapshot=snapshot).model_dump(mode="json"))
    session.add(row)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        if session.get(GeneratedArtifact, data.request_id) is None:
            raise HTTPException(409, "Nie potwierdzono zapisu zestawu.") from None
        return create_set(session, owner, data)
    session.refresh(row)
    return read_row(row), True


def approve_set(session: Session, owner: UUID, ident: UUID, data: ApprovalRequest) -> SetRead:
    original = get_set(session, owner, ident)
    if original.review_hash != data.expected_hash:
        raise HTTPException(409, "Zestaw zmienił się. Przejrzyj go ponownie.")
    if original.status == "READY":
        return original
    _, digest = catalog()
    if original.content.snapshot.catalog_hash != digest:
        raise HTTPException(409, "Katalog zmienił się; utwórz nowy zestaw do przeglądu.")
    content = original.content.model_copy(update={"approval": Decision(
        content_hash=original.review_hash, approved_at=datetime.now(timezone.utc))})
    session.execute(update(GeneratedArtifact).where(GeneratedArtifact.id == ident,
        GeneratedArtifact.owner_id == owner, GeneratedArtifact.status == "DRAFT",
        GeneratedArtifact.content == original.content.model_dump(mode="json"),
        GeneratedArtifact.title == original.title).values(status="READY", content=content.model_dump(mode="json"))
        .execution_options(synchronize_session=False))
    session.commit()
    session.expire_all()
    result = get_set(session, owner, ident)
    if result.status != "READY" or result.review_hash != original.review_hash:
        raise HTTPException(409, "Zestaw zmienił się podczas zatwierdzania.")
    return result

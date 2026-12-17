from uuid import UUID
from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.assessments.grading import assess
from app.assessments.models import AssessmentPage, AssessmentRead, AssessmentStored
from app.db.models import Assessment, GeneratedArtifact, StudentProfile
from app.materials.approval_integrity import ReviewSnapshot
from app.students.service import ensure_active_owner
from app.validation.service import fingerprint, validate_worksheet

def read_row(row: Assessment) -> AssessmentRead:
    try:
        data = AssessmentStored.model_validate(row.content)
        request = data.request
        if (request.request_id, request.material_id, request.student_id) != (row.id, row.material_id, row.student_id):
            raise ValueError('Identity mismatch')
        if fingerprint(request) != row.request_hash or validate_worksheet(data.worksheet).status != 'VERIFIED':
            raise ValueError('Changed source')
        source = ReviewSnapshot(id=row.material_id, title=data.material_title, worksheet=data.worksheet, report=validate_worksheet(data.worksheet))
        if fingerprint(source) != request.expected_hash:
            raise ValueError('Source hash differs')
        if fingerprint(assess(data.worksheet, request.answers)) != fingerprint(data.report):
            raise ValueError('Changed result')
        return AssessmentRead(id=row.id, material_id=row.material_id, student_id=row.student_id, created_at=row.created_at, material_title=data.material_title, student_pseudonym=data.student_pseudonym, report=data.report)
    except (ValidationError, ValueError):
        raise HTTPException(503, 'Zapis oceny wymaga sprawdzenia. Nie zmieniono danych.') from None

def detail(session: Session, owner: UUID, ident: UUID) -> AssessmentRead:
    ensure_active_owner(session, owner)
    row = session.scalar(select(Assessment).where(Assessment.id == ident, Assessment.owner_id == owner))
    if row is None:
        raise HTTPException(404, 'Nie znaleziono oceny.')
    return read_row(row)

def history(session: Session, owner: UUID, material_id: UUID, student_id: UUID | None, offset: int) -> AssessmentPage:
    ensure_active_owner(session, owner)
    source = session.get(GeneratedArtifact, material_id)
    if source is None or source.owner_id != owner:
        raise HTTPException(404, 'Nie znaleziono materiału.')
    query = select(Assessment).where(Assessment.owner_id == owner, Assessment.material_id == material_id)
    if student_id is not None:
        student = session.get(StudentProfile, student_id)
        if student is None or student.owner_id != owner:
            raise HTTPException(404, 'Nie znaleziono ucznia.')
        query = query.where(Assessment.student_id == student_id)
    total = session.scalar(select(func.count()).select_from(query.subquery())) or 0
    rows = session.scalars(query.order_by(Assessment.created_at.desc(), Assessment.id.desc()).offset(offset).limit(10))
    return AssessmentPage(items=[read_row(row) for row in rows], total=total, offset=offset, limit=10)

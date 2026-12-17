from uuid import UUID
from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.assessments.grading import assess
from app.assessments.inputs import AssessmentCreate
from app.assessments.models import AssessmentRead, AssessmentStored
from app.assessments.reading import read_row
from app.db.models import Assessment, StudentProfile
from app.materials.approval_integrity import review_hash
from app.materials.reading import read_material
from app.students.service import ensure_active_owner
from app.validation.service import fingerprint

def repeated(row: Assessment | None, owner: UUID, request: AssessmentCreate) -> AssessmentRead:
    if row is None or row.owner_id != owner or row.request_hash != fingerprint(request):
        raise HTTPException(409, 'ID dotyczy innego zapisu. Sprawdź historię odpowiedzi.')
    return read_row(row)

def save(session: Session, owner: UUID, request: AssessmentCreate) -> tuple[AssessmentRead, bool]:
    request = AssessmentCreate.model_validate(request.model_dump())
    ensure_active_owner(session, owner)
    existing = session.get(Assessment, request.request_id)
    if existing is not None:
        return (repeated(existing, owner, request), False)
    student = session.get(StudentProfile, request.student_id)
    if student is None or student.owner_id != owner:
        raise HTTPException(404, 'Nie znaleziono ucznia.')
    material = read_material(session, owner, request.material_id)
    if material.status != 'READY' or review_hash(material) != request.expected_hash:
        raise HTTPException(409, 'Wymagany zatwierdzony materiał w aktualnie otwartej wersji.')
    try:
        report = assess(material.content.worksheet, request.answers)
    except ValueError:
        raise HTTPException(422, 'Odpowiedzi nie odpowiadają zadaniom tego materiału.') from None
    stored = AssessmentStored(schema_version='assessment-v1', request=request, worksheet=material.content.worksheet, report=report, material_title=material.title, student_pseudonym=student.pseudonym)
    row = Assessment(id=request.request_id, owner_id=owner, student_id=request.student_id, material_id=request.material_id, request_hash=fingerprint(request), content=stored.model_dump(mode='json'))
    session.add(row)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        return (repeated(session.get(Assessment, request.request_id), owner, request), False)
    session.refresh(row)
    return (read_row(row), True)

from typing import Annotated, Any, Literal
from uuid import UUID
from fastapi import APIRouter, HTTPException, Query, Request, Response
from sqlalchemy import func, select
from app.auth.access import Identity
from app.auth.models import Account
from app.cke_bank.router import parameters
from app.db.models import StudentProfile
from app.students.router import Database, Owner, private_response
from app.tutoring.service import pupil
from app.cke_assignments import service
from app.cke_assignments.ai import calls, hint
from app.cke_assignments.models import Action, Assign, Grade

router = APIRouter(prefix="/cke-work", tags=["Zestawy CKE ucznia"])
Offset = Annotated[int, Query(ge=0, le=1000000)]
State = Literal["", "ASSIGNED", "IN_PROGRESS", "SUBMITTED", "GRADED"]

@router.get("/teacher/students")
def students(owner: Owner, db: Database, request: Request, response: Response, offset: Offset = 0) -> dict[str, Any]:
    parameters(request, {"offset"})
    filters = (StudentProfile.owner_id == owner, Account.owner_id == owner, Account.role == "STUDENT", Account.active.is_(True))
    query = select(StudentProfile).join(Account, Account.student_id == StudentProfile.id).where(*filters)
    rows = db.scalars(query.order_by(StudentProfile.pseudonym, StudentProfile.id).offset(offset).limit(20)).all()
    total = db.scalar(select(func.count()).select_from(StudentProfile).join(Account, Account.student_id == StudentProfile.id).where(*filters)) or 0
    private_response(response)
    return {"schema_version": "cke-student-options-v1", "items": [{"id": str(s.id), "pseudonym": s.pseudonym} for s in rows], "total": total, "offset": offset, "limit": 20}

@router.post("/teacher/assignments")
def assign(data: Assign, owner: Owner, db: Database, request: Request, response: Response) -> dict[str, Any]:
    parameters(request, set())
    result, created = service.create(db, owner, data)
    private_response(response)
    response.status_code = 201 if created else 200
    return result

@router.get("/teacher/assignments")
def teacher_list(owner: Owner, db: Database, request: Request, response: Response,
                 student: UUID | None = None, state: State = "", offset: Offset = 0) -> dict[str, Any]:
    parameters(request, {"student", "state", "offset"})
    private_response(response)
    return service.listing(db, owner, student, offset, state, True)

@router.get("/teacher/assignments/{ident}")
def teacher_detail(ident: UUID, owner: Owner, db: Database, request: Request, response: Response) -> dict[str, Any]:
    parameters(request, set())
    result = service.view(service.owned(db, owner, ident), True)
    result["ai_calls"] = calls(db, owner, ident)
    private_response(response)
    return result

@router.post("/teacher/assignments/{ident}/grade")
def grade(ident: UUID, data: Grade, owner: Owner, db: Database, request: Request, response: Response) -> dict[str, Any]:
    parameters(request, set())
    result = service.grade(db, owner, ident, data)
    private_response(response)
    return result

@router.get("/teacher/students/{student}/progress")
def teacher_progress(student: UUID, owner: Owner, db: Database, request: Request, response: Response) -> dict[str, Any]:
    parameters(request, set())
    if db.scalar(select(StudentProfile.id).where(StudentProfile.id == student, StudentProfile.owner_id == owner)) is None:
        raise HTTPException(404, "Nie znaleziono ucznia.")
    private_response(response)
    return service.progress(db, owner, student)

@router.get("/learner/assignments")
def learner_list(account: Identity, db: Database, request: Request, response: Response, state: State = "", offset: Offset = 0) -> dict[str, Any]:
    parameters(request, {"state", "offset"})
    private_response(response)
    return service.listing(db, account.owner_id, pupil(account), offset, state)

@router.get("/learner/progress")
def learner_progress(account: Identity, db: Database, request: Request, response: Response) -> dict[str, Any]:
    parameters(request, set())
    private_response(response)
    return service.progress(db, account.owner_id, pupil(account))

@router.get("/learner/assignments/{ident}")
def learner_detail(ident: UUID, account: Identity, db: Database, request: Request, response: Response) -> dict[str, Any]:
    parameters(request, set())
    private_response(response)
    return service.view(service.learner_owned(db, account, ident))

@router.post("/learner/assignments/{ident}/actions")
def action(ident: UUID, data: Action, account: Identity, db: Database, request: Request, response: Response) -> dict[str, Any]:
    parameters(request, set())
    result = hint(db, account, ident, data) if data.action == "ai_hint" else service.act(db, account, ident, data)
    private_response(response)
    return result

@router.get("/learner/assignments/{ident}/pages/{task_id}/{page}")
def image(ident: UUID, task_id: str, page: int, account: Identity, db: Database, request: Request) -> Response:
    parameters(request, set())
    return Response(service.page_image(db, account, ident, task_id, page), media_type="image/jpeg",
        headers={"Cache-Control": "no-store", "X-AgentAI-Service": "agentai-api", "X-Content-Type-Options": "nosniff"})

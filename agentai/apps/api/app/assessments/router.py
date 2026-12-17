from typing import Annotated
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from app.assessments.inputs import AssessmentCreate
from app.assessments.models import AssessmentPage, AssessmentRead
from app.assessments.reading import detail, history
from app.assessments.saving import save
from app.students.router import Database, Owner, private_response

def valid_query(request: Request) -> None:
    allowed = {'material_id', 'student_id', 'offset'} if request.method == 'GET' and request.url.path == '/assessments' else set()
    if any((name not in allowed or len(request.query_params.getlist(name)) != 1 for name in request.query_params)):
        raise HTTPException(400, 'Nieprawidłowe parametry oceny.')
router = APIRouter(prefix='/assessments', tags=['Odpowiedzi ucznia — lokalna ocena'], dependencies=[Depends(valid_query)])

@router.post('', response_model=AssessmentRead, status_code=201)
def create(data: AssessmentCreate, owner: Owner, session: Database, response: Response) -> AssessmentRead:
    result, created = save(session, owner, data)
    private_response(response)
    response.status_code = 201 if created else 200
    return result

@router.get('', response_model=AssessmentPage)
def listing(material_id: UUID, owner: Owner, session: Database, response: Response, student_id: UUID | None=None, offset: Annotated[int, Query(ge=0, le=1000000)]=0) -> AssessmentPage:
    private_response(response)
    return history(session, owner, material_id, student_id, offset)

@router.get('/{assessment_id}', response_model=AssessmentRead)
def reading(assessment_id: UUID, owner: Owner, session: Database, response: Response) -> AssessmentRead:
    private_response(response)
    return detail(session, owner, assessment_id)

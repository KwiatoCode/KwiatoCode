from typing import Annotated
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from app.students.router import Database, Owner, private_response
from app.study_plans.inputs import PlanCreate
from app.study_plans.models import PlanPage, PlanRead
from app.study_plans.reading import history
from app.study_plans.saving import save

def valid_query(request: Request) -> None:
    allowed = {'student_id', 'offset'} if request.method == 'GET' else set()
    if any(k not in allowed or len(request.query_params.getlist(k)) != 1 for k in request.query_params):
        raise HTTPException(400, 'Nieprawidłowe parametry planu.')
router = APIRouter(prefix='/study-plans', tags=['Propozycje powtórek — bez AI'], dependencies=[Depends(valid_query)])

@router.post('', response_model=PlanRead, status_code=201)
def create(data: PlanCreate, owner: Owner, session: Database, response: Response) -> PlanRead:
    result, created = save(session, owner, data)
    private_response(response)
    response.status_code = 201 if created else 200
    return result

@router.get('', response_model=PlanPage)
def listing(student_id: UUID, owner: Owner, session: Database, response: Response,
    offset: Annotated[int, Query(ge=0, le=1000000)] = 0) -> PlanPage:
    private_response(response)
    return history(session, owner, student_id, offset)

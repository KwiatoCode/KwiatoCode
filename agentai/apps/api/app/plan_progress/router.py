from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from app.plan_progress.models import ChangeReceipt, PlanProgress, SessionChange
from app.plan_progress.reading import owned_plan, snapshot
from app.plan_progress.saving import save
from app.students.router import Database, Owner, private_response

def no_query(request: Request) -> None:
    if request.query_params:
        raise HTTPException(400, 'Ta operacja nie przyjmuje parametrów zapytania.')

router = APIRouter(prefix='/study-plans', tags=['Realizacja sesji — bez AI'], dependencies=[Depends(no_query)])

@router.get('/{plan_id}/progress', response_model=PlanProgress)
def read(plan_id: UUID, owner: Owner, session: Database, response: Response) -> PlanProgress:
    private_response(response)
    return snapshot(session, owned_plan(session, owner, plan_id))

@router.post('/{plan_id}/progress', response_model=ChangeReceipt, status_code=201)
def change(plan_id: UUID, data: SessionChange, owner: Owner, session: Database, response: Response) -> ChangeReceipt:
    result, created = save(session, owner, plan_id, data)
    private_response(response)
    response.status_code = 201 if created else 200
    return result

from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from app.progress.models import StudentProgress
from app.progress.reading import progress
from app.students.router import Database, Owner, private_response

def no_query(request: Request) -> None:
    if request.query_params:
        raise HTTPException(400, 'Ten widok nie przyjmuje dodatkowych parametrów.')

router = APIRouter(prefix='/students', tags=['Historia ucznia — tylko odczyt'], dependencies=[Depends(no_query)])

@router.get('/{student_id}/progress', response_model=StudentProgress)
def read_progress(student_id: UUID, owner: Owner, session: Database, response: Response) -> StudentProgress:
    private_response(response)
    return progress(session, owner, student_id)

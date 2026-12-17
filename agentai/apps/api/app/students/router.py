from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from app.db.engine import database_session
from app.auth.access import require_tutor
from app.students.schemas import StudentCreate, StudentPage, StudentRead
from app.students.service import create_student, list_students

router = APIRouter(prefix="/students", tags=["Uczniowie — lokalnie"])
Owner = Annotated[UUID, Depends(require_tutor)]
Database = Annotated[Session, Depends(database_session)]


def private_response(response: Response) -> None:
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-AgentAI-Service"] = "agentai-api"


@router.get("", response_model=StudentPage)
def read_students(owner: Owner, session: Database, response: Response,
                  offset: Annotated[int, Query(ge=0, le=1000000)] = 0,
                  limit: Annotated[int, Query(ge=1, le=50)] = 20) -> StudentPage:
    private_response(response)
    return list_students(session, owner, offset, limit)


@router.post("", response_model=StudentRead, status_code=201)
def add_student(data: StudentCreate, owner: Owner, session: Database, response: Response) -> StudentRead:
    result, created = create_student(session, owner, data)
    private_response(response)
    response.status_code = 201 if created else 200
    return result

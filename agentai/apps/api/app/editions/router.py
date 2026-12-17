from uuid import UUID
from fastapi import APIRouter, HTTPException, Request, Response
from app.editions.models import StudentEdition, TeacherEdition
from app.editions.service import approved_material, student_edition, teacher_edition
from app.students.router import Database, Owner, private_response

router = APIRouter(prefix="/materials", tags=["Oddzielne wersje zatwierdzonego materiału"])


def no_query(request: Request) -> None:
    if request.url.query:
        raise HTTPException(400, "Ta wersja nie przyjmuje dodatkowych parametrów.")


@router.get("/{material_id}/editions/student", response_model=StudentEdition)
def student(material_id: UUID, request: Request, owner: Owner,
            session: Database, response: Response) -> StudentEdition:
    no_query(request)
    result = student_edition(approved_material(session, owner, material_id))
    private_response(response)
    return result


@router.get("/{material_id}/editions/teacher", response_model=TeacherEdition)
def teacher(material_id: UUID, request: Request, owner: Owner,
            session: Database, response: Response) -> TeacherEdition:
    no_query(request)
    result = teacher_edition(approved_material(session, owner, material_id))
    private_response(response)
    return result

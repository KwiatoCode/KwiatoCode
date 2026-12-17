from typing import Annotated
from uuid import UUID
from fastapi import APIRouter, Query, Response
from app.materials.approval_models import ApprovalRequest
from app.materials.approving import approve_material
from app.materials.reading import list_materials, read_material
from app.materials.saving import save_material
from app.materials.schemas import MaterialCreate, MaterialPage, MaterialRead
from app.students.router import Database, Owner, private_response

router = APIRouter(prefix="/materials", tags=["Materiały — lokalne szkice"])


@router.get("", response_model=MaterialPage)
def materials(owner: Owner, session: Database, response: Response,
              offset: Annotated[int, Query(ge=0, le=1000000)] = 0,
              limit: Annotated[int, Query(ge=1, le=20)] = 20) -> MaterialPage:
    private_response(response)
    return list_materials(session, owner, offset, limit)


@router.get("/{material_id}", response_model=MaterialRead)
def detail(material_id: UUID, owner: Owner, session: Database, response: Response) -> MaterialRead:
    private_response(response)
    return read_material(session, owner, material_id)


@router.post("", response_model=MaterialRead, status_code=201)
def create(data: MaterialCreate, owner: Owner, session: Database, response: Response) -> MaterialRead:
    result, created = save_material(session, owner, data)
    private_response(response)
    response.status_code = 201 if created else 200
    return result


@router.post("/{material_id}/approve", response_model=MaterialRead)
def approve(material_id: UUID, data: ApprovalRequest, owner: Owner,
            session: Database, response: Response) -> MaterialRead:
    result = approve_material(session, owner, material_id, data)
    private_response(response)
    return result

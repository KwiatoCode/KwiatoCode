from typing import Literal
from uuid import UUID
from fastapi import APIRouter, Request, Response
from pydantic import BaseModel, ConfigDict, field_validator
from app.ai_live.router import response_headers
from app.ai_materials.service import import_trial
from app.materials.schemas import MaterialRead
from app.students.router import Database, Owner


class ImportRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    confirmed: Literal[True]

    @field_validator("confirmed", mode="before")
    @classmethod
    def consent(cls, value: object) -> bool:
        if value is not True:
            raise ValueError("Explicit save confirmation required")
        return True


router = APIRouter(prefix="/ai/live", tags=["AI — import zapisanej próby bez wywołania modelu"])


@router.post("/trials/{call_id}/material", response_model=MaterialRead, status_code=201)
def create_material(call_id: UUID, data: ImportRequest, request: Request, response: Response,
                    owner: Owner, session: Database) -> MaterialRead:
    response_headers(request, response)
    result, created = import_trial(session, owner, call_id)
    response.status_code = 201 if created else 200
    return result

from typing import Annotated
from uuid import UUID
from fastapi import APIRouter, Depends, Response
from app.auth.access import require_tutor
from app.validation.report import MathReport, ValidationRequest
from app.validation.service import validate_worksheet

router = APIRouter(prefix="/generation", tags=["Niezależna walidacja matematyczna"])
Owner = Annotated[UUID, Depends(require_tutor)]


@router.post("/validate", response_model=MathReport)
def validate(data: ValidationRequest, _owner: Owner, response: Response) -> MathReport:
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-AgentAI-Service"] = "agentai-api"
    # No persistence, auto-approval, secrets in responses, LLM or executable input.
    return validate_worksheet(data.worksheet)

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, Response

from app.ai.config import AIConfigurationError, current_status
from app.ai.models import AIStatus
from app.auth.access import require_tutor

router = APIRouter(prefix="/ai", tags=["AI — konfiguracja bez wywołań"])
Owner = Annotated[UUID, Depends(require_tutor)]


@router.get("/status", response_model=AIStatus)
def status(request: Request, _owner: Owner, response: Response) -> AIStatus:
    if request.url.query:
        raise HTTPException(400, "Ten odczyt nie przyjmuje parametrów.")
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-AgentAI-Service"] = "agentai-api"
    try:
        return current_status()
    except AIConfigurationError:
        raise HTTPException(503, "Nie można odczytać konfiguracji AI. Generator szablonowy pozostaje dostępny.") from None

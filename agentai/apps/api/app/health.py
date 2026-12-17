from fastapi import APIRouter, Response

from app.schemas import HealthResponse

router = APIRouter(tags=["Stan API"])


@router.get("/health", response_model=HealthResponse)
def health(response: Response) -> HealthResponse:
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-AgentAI-Service"] = "agentai-api"
    return HealthResponse(status="ok")

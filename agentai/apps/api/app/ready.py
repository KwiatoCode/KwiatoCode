from typing import Literal

from fastapi import APIRouter
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.exc import SQLAlchemyError

from app.db.config import DatabaseConfigurationError
from app.db.engine import get_engine
from app.db.readiness import SchemaNotReady, check_database

router = APIRouter(tags=["Gotowość bazy"])


class ReadyResponse(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    status: Literal["ok"] = "ok"
    database: Literal["ok"] = "ok"
    schema_status: Literal["ok"] = Field(default="ok", alias="schema")


@router.get("/ready", response_model=ReadyResponse, responses={503: {"description": "Baza niegotowa"}})
def ready() -> JSONResponse:
    headers = {"Cache-Control": "no-store", "X-AgentAI-Service": "agentai-api"}
    try:
        check_database(get_engine())
    except (DatabaseConfigurationError, SchemaNotReady, SQLAlchemyError, OSError):
        # Never return a connection URL, password, SQL parameters or a traceback.
        return JSONResponse({"status": "unavailable"}, status_code=503, headers=headers)
    return JSONResponse(ReadyResponse().model_dump(by_alias=True), headers=headers)

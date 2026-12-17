from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException
from starlette.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

from app.db.config import DatabaseConfigurationError

HEADERS = {"Cache-Control": "no-store", "X-AgentAI-Service": "agentai-api"}


def install_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, _error: RequestValidationError) -> JSONResponse:
        # Do not echo raw input or database values in error responses.
        detail = ("Sprawdź odpowiedzi, kolejność zadań, czas i potwierdzenie zapisu."
                  if request.url.path.startswith("/assessments")
                  else "Sprawdź poziom, identyfikator próby i jawne potwierdzenie kosztu."
                  if request.url.path.startswith("/ai/live/")
                  else "Sprawdź temat, poziom, liczbę zadań, czas i numer zestawu."
                  if request.url.path.startswith("/generation/")
                  else "Sprawdź tytuł i format zapisywanego szkicu."
                  if request.url.path.startswith("/materials")
                  else "Sprawdź pseudonim i wartości pól formularza.")
        return JSONResponse({"detail": detail},
                            status_code=422, headers=HEADERS)

    @app.exception_handler(HTTPException)
    async def http_error(_request: Request, error: HTTPException) -> JSONResponse:
        return JSONResponse({"detail": error.detail}, status_code=error.status_code,
                            headers={**(error.headers or {}), **HEADERS})

    @app.exception_handler(SQLAlchemyError)
    @app.exception_handler(DatabaseConfigurationError)
    async def database_error(_request: Request, _error: Exception) -> JSONResponse:
        return JSONResponse({"detail": "Baza danych jest chwilowo niedostępna."},
                            status_code=503, headers=HEADERS)

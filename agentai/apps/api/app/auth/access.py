from collections.abc import Iterator
import hmac
import re
from typing import Annotated
from uuid import UUID
from fastapi import Depends, HTTPException, Request
from sqlalchemy.orm import Session
from app.auth.config import COOKIE, internet_mode, public_origin
from app.auth.models import Account
from app.auth.service import current_account
from app.db.engine import database_session, get_engine
from app.local_access import internal_token, require_local_tutor

Database = Annotated[Session, Depends(database_session)]


def require_bridge(request: Request) -> None:
    supplied = request.headers.get("x-agentai-internal", "")
    if not re.fullmatch(r"[a-f0-9]{64}", supplied) or not hmac.compare_digest(supplied, internal_token()):
        raise HTTPException(403, "Brak dostępu.")
    if internet_mode():
        origin = public_origin()
        if request.method not in {"GET", "HEAD", "OPTIONS"} and request.headers.get("origin") != origin:
            raise HTTPException(403, "Nieprawidłowe źródło żądania.")


def require_account(request: Request, session: Database) -> Account:
    if not internet_mode():
        raise HTTPException(404, "Moduł internetowy jest wyłączony.")
    require_bridge(request)
    return current_account(session, request.cookies.get(COOKIE, ""))

Identity = Annotated[Account, Depends(require_account)]


def tutor_database() -> Iterator[Session | None]:
    # Stateless local routes must not acquire a database merely to check a token.
    if internet_mode():
        with Session(get_engine()) as session:
            yield session
    else:
        yield None

TutorDatabase = Annotated[Session | None, Depends(tutor_database)]


def require_tutor(request: Request, session: TutorDatabase) -> UUID:
    if not internet_mode():
        return require_local_tutor(request.headers.get("x-agentai-internal"))
    if session is None:
        raise HTTPException(503, "Brak sesji autoryzacji.")
    account = require_account(request, session)
    if account.must_change_password:
        raise HTTPException(403, "Najpierw zmień hasło startowe.")
    if account.role != "TEACHER":
        raise HTTPException(403, "Funkcja nauczyciela.")
    return account.owner_id

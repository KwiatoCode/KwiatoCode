from hashlib import sha256
from typing import Literal
from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import delete
from app.auth.access import Database, Identity, require_bridge
from app.auth.config import COOKIE, internet_mode
from app.auth.models import Account, LoginSession
from app.auth.passwords import hash_password, normalize_username, verify_password
from app.auth.service import login

router = APIRouter(prefix="/auth", tags=["Konta internetowe"])


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    username: str = Field(min_length=3, max_length=64)
    password: str = Field(min_length=15, max_length=128)

    @field_validator("username")
    @classmethod
    def clean_username(cls, value: str) -> str:
        return normalize_username(value)


class PasswordChange(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    current_password: str = Field(min_length=15, max_length=128)
    new_password: str = Field(min_length=15, max_length=128)


class IdentityView(BaseModel):
    role: Literal["TEACHER", "STUDENT"]
    must_change_password: bool


def identity(account: Account) -> IdentityView:
    if account.role not in {"TEACHER", "STUDENT"}:
        raise HTTPException(403, "Konto niedostępne.")
    return IdentityView(role="TEACHER" if account.role == "TEACHER" else "STUDENT",
                        must_change_password=account.must_change_password)


def private(response: Response) -> None:
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-AgentAI-Service"] = "agentai-api"


@router.post("/login", response_model=IdentityView)
def sign_in(data: LoginRequest, request: Request, response: Response, session: Database) -> IdentityView:
    if not internet_mode():
        raise HTTPException(404, "Moduł internetowy jest wyłączony.")
    require_bridge(request)
    if request.url.query:
        raise HTTPException(400, "Nie przyjmujemy parametrów w adresie.")
    account, token = login(session, data.username, data.password)
    private(response)
    response.set_cookie(COOKIE, token, max_age=8 * 3600, httponly=True, secure=True, samesite="strict", path="/")
    return identity(account)


@router.get("/me", response_model=IdentityView)
def me(account: Identity, response: Response) -> IdentityView:
    private(response)
    return identity(account)


@router.post("/logout", status_code=204)
def sign_out(account: Identity, request: Request, response: Response, session: Database) -> None:
    token = request.cookies.get(COOKIE, "")
    session.execute(delete(LoginSession).where(LoginSession.digest == sha256(token.encode()).hexdigest(),
                                               LoginSession.account_id == account.id))
    session.commit()
    private(response)
    response.delete_cookie(COOKIE, secure=True, httponly=True, samesite="strict", path="/")


@router.post("/password", status_code=204)
def change_password(data: PasswordChange, account: Identity, response: Response, session: Database) -> None:
    from app.auth.service import guard_login
    guard_login(session, account.username)
    if not verify_password(data.current_password, account.password_hash):
        raise HTTPException(401, "Nieprawidłowe hasło.")
    if data.current_password == data.new_password:
        raise HTTPException(422, "Nowe hasło musi być inne.")
    try:
        account.password_hash = hash_password(data.new_password)
    except ValueError as error:
        raise HTTPException(422, str(error)) from None
    account.must_change_password = False
    session.execute(delete(LoginSession).where(LoginSession.account_id == account.id))
    session.commit()
    private(response)
    response.delete_cookie(COOKIE, secure=True, httponly=True, samesite="strict", path="/")

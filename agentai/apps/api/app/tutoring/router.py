from typing import Any, Literal
from uuid import UUID
from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel, ConfigDict, Field, model_validator
from typing import Self
from sqlalchemy import select
from app.auth.access import Identity
from app.auth.router import private
from app.students.router import Database, Owner
from app.tutoring.curriculum import SKILLS, VERSION, catalogue, digest
from app.tutoring.models import TeachingGrant, TutorCall
from app.tutoring.service import (
    pupil,
    profile_lock,
    history,
    scores,
    session_view,
    start,
    act,
    owned,
)
from app.tutoring.ai import ai_hint

router = APIRouter(tags=["Sesje nauki"])


class GrantRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    version: int = Field(ge=0)
    catalog_hash: str = Field(pattern="^[a-f0-9]{64}$")
    skills: list[str] = Field(max_length=29)
    confirm_review: Literal[True]
    session_limit_grosz: int = Field(default=0, ge=0, le=1000)
    month_limit_grosz: int = Field(default=0, ge=0, le=100000)

    @model_validator(mode="after")
    def check(self) -> Self:
        if (
            len(set(self.skills)) != len(self.skills)
            or any(s not in SKILLS for s in self.skills)
            or self.month_limit_grosz < self.session_limit_grosz
        ):
            raise ValueError("Nieprawidłowy zakres lub limit.")
        return self


class StartRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    request_id: UUID = Field(strict=False)
    skill: str = Field(default="AUTO", max_length=32)


class ActionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    request_id: UUID = Field(strict=False)
    version: int = Field(ge=1)
    action: Literal["answer", "hint", "next", "skip", "stop", "ai_hint"]
    answer: str = Field(default="", max_length=300)


def grant_view(row: TeachingGrant | None) -> dict[str, Any]:
    return {
        "version": row.version if row else 0,
        "catalog_hash": row.catalog_hash if row else digest(),
        "skills": row.skills if row else [],
        "session_limit_grosz": row.session_limit_grosz if row else 0,
        "month_limit_grosz": row.month_limit_grosz if row else 0,
    }


@router.get("/tutoring/catalog")
def teacher_catalog(owner: Owner, response: Response) -> dict[str, Any]:
    private(response)
    return {
        "version": VERSION,
        "catalog_hash": digest(),
        "coverage": "PARTIAL_BASIC",
        "skills": catalogue(),
    }


@router.get("/tutoring/students/{student_id}")
def teacher_student(
    student_id: UUID, owner: Owner, db: Database, response: Response
) -> dict[str, Any]:
    profile_lock(db, owner, student_id)
    rows = history(db, owner, student_id)
    calls = db.scalars(
        select(TutorCall)
        .where(TutorCall.owner_id == owner, TutorCall.student_id == student_id)
        .order_by(TutorCall.created_at.desc())
        .limit(20)
    )
    private(response)
    return {
        "grant": grant_view(db.get(TeachingGrant, student_id)),
        "progress": scores(rows),
        "sessions": [session_view(r) for r in rows[:20]],
        "calls": [
            {
                "id": str(c.id),
                "state": c.state,
                "counted_grosz": c.counted_grosz,
                "created_at": c.created_at.isoformat(),
            }
            for c in calls
        ],
    }


@router.put("/tutoring/students/{student_id}")
def save_grant(
    student_id: UUID, data: GrantRequest, owner: Owner, db: Database, response: Response
) -> dict[str, Any]:
    profile_lock(db, owner, student_id)
    row = db.get(TeachingGrant, student_id)
    if data.catalog_hash != digest() or data.version != (row.version if row else 0):
        raise HTTPException(409, "Program zmienił się; odśwież i sprawdź zakres.")
    if row is None:
        row = TeachingGrant(
            student_id=student_id, owner_id=owner, version=1, catalog_hash=digest(), skills=[]
        )
        db.add(row)
    else:
        row.version += 1
    row.skills = data.skills
    row.catalog_hash = digest()
    row.session_limit_grosz = data.session_limit_grosz
    row.month_limit_grosz = data.month_limit_grosz
    db.commit()
    private(response)
    return grant_view(row)


@router.get("/learning/home")
def dashboard(account: Identity, db: Database, response: Response) -> dict[str, Any]:
    student = pupil(account)
    rows = history(db, account.owner_id, student)
    grant = db.get(TeachingGrant, student)
    allowed = grant.skills if grant and grant.catalog_hash == digest() else []
    private(response)
    return {
        "skills": [{"id": s, "title": SKILLS[s][1]} for s in allowed],
        "progress": scores(rows),
        "sessions": [session_view(r) for r in rows[:20]],
        "ai_enabled": bool(grant and grant.session_limit_grosz > 0 and grant.month_limit_grosz > 0),
        "coverage": "PARTIAL_BASIC",
    }


@router.post("/learning/sessions")
def begin(
    data: StartRequest, account: Identity, db: Database, response: Response
) -> dict[str, Any]:
    result = start(db, account, data.request_id, data.skill)
    private(response)
    return result


@router.get("/learning/sessions/{ident}")
def read_session(
    ident: UUID, account: Identity, db: Database, response: Response
) -> dict[str, Any]:
    result = session_view(owned(db, account, ident))
    private(response)
    return result


@router.post("/learning/sessions/{ident}/actions")
def action(
    ident: UUID, data: ActionRequest, account: Identity, db: Database, response: Response
) -> dict[str, Any]:
    if data.action != "answer" and data.answer:
        raise HTTPException(422, "Ta operacja nie przyjmuje odpowiedzi.")
    result = (
        ai_hint(db, account, ident, data.request_id, data.version)
        if data.action == "ai_hint"
        else act(db, account, ident, data.request_id, data.version, data.action, data.answer)
    )
    private(response)
    return result

from typing import Any
from copy import deepcopy
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from uuid import UUID
import secrets
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.auth.models import Account
from app.auth.service import utc
from app.db.models.student import StudentProfile
from app.tutoring.curriculum import SKILLS, Exercise, digest, generate, grade
from app.tutoring.models import LearningSession, TeachingGrant

MAX_TASKS = 5


def pupil(account: Account) -> UUID:
    if account.role != "STUDENT" or account.student_id is None or account.must_change_password:
        raise HTTPException(403, "Wymagane aktywne konto ucznia.")
    return account.student_id


def profile_lock(db: Session, owner: UUID, student: UUID) -> None:
    if (
        db.scalar(
            select(StudentProfile)
            .where(StudentProfile.id == student, StudentProfile.owner_id == owner)
            .with_for_update()
        )
        is None
    ):
        raise HTTPException(404, "Nie znaleziono profilu.")


def grant_for(db: Session, owner: UUID, student: UUID) -> TeachingGrant:
    row = db.get(TeachingGrant, student)
    if row is None or row.owner_id != owner or row.catalog_hash != digest() or not row.skills:
        raise HTTPException(409, "Nauczyciel musi zatwierdzić aktualny program nauki.")
    return row


def history(db: Session, owner: UUID, student: UUID) -> list[LearningSession]:
    return list(
        db.scalars(
            select(LearningSession)
            .where(LearningSession.owner_id == owner, LearningSession.student_id == student)
            .order_by(LearningSession.created_at.desc(), LearningSession.id.desc())
            .limit(200)
        )
    )


def scores(rows: list[LearningSession]) -> dict[str, dict[str, int]]:
    result = {key: {"attempted": 0, "correct": 0, "independent": 0} for key in SKILLS}
    for row in rows:
        for task in row.content["tasks"]:
            if task["finished"]:
                group = result[task["exercise"]["skill"]]
                group["attempted"] += 1
                if task["grade"] == "CORRECT":
                    group["correct"] += 1
                    if not task["hints"] and len(task["answers"]) == 1:
                        group["independent"] += 1
    return result


def new_task(skill: str) -> dict[str, Any]:
    exercise = generate(skill, secrets.randbits(32))
    # Refuse even generated material unless independent verifier agrees.
    answer = ";".join(exercise.expected)
    if skill == "inequality":
        answer = ("x>=" if exercise.parameters["a"] > 0 else "x<=") + answer
    if grade(exercise, answer) != "CORRECT":
        raise HTTPException(503, "Zadanie nie przeszło walidacji.")
    return {
        "exercise": exercise.dump(),
        "answers": [],
        "hints": [],
        "grade": "UNANSWERED",
        "finished": False,
    }


def choose(
    skills: list[str], statistics: dict[str, dict[str, int]], previous: str | None = None
) -> str:
    # Prefer unseen/weak areas; avoid immediate repetition when another area is available.
    pool = [s for s in skills if s != previous] or skills
    return min(
        pool,
        key=lambda key: (
            statistics[key]["independent"] / max(1, statistics[key]["attempted"]),
            statistics[key]["attempted"],
            skills.index(key),
        ),
    )


def expired(row: LearningSession) -> bool:
    return utc(row.created_at) + timedelta(hours=1) <= datetime.now(UTC)


def session_view(row: LearningSession) -> dict[str, Any]:
    data = row.content
    task = data["tasks"][-1]
    exercise = Exercise(**task["exercise"])
    status = "EXPIRED" if row.status == "ACTIVE" and expired(row) else row.status
    closed = status != "ACTIVE"
    return {
        "id": str(row.id),
        "version": row.version,
        "status": status,
        "number": len(data["tasks"]),
        "total": MAX_TASKS,
        "task": {
            **exercise.public(),
            "hints": task["hints"],
            "answers": task["answers"],
            "grade": task["grade"],
            "finished": task["finished"],
            "solution": exercise.solution if task["finished"] or closed else None,
        },
        "summary": [
            {
                "skill": t["exercise"]["skill"],
                "title": SKILLS[t["exercise"]["skill"]][1],
                "grade": t["grade"],
                "assisted": bool(t["hints"]),
                "finished": t["finished"],
            }
            for t in data["tasks"]
        ],
        "ai_pending": data.get("ai_pending"),
        "ai_status": data.get("ai_status"),
        "created_at": row.created_at.isoformat(),
    }


def owned(db: Session, account: Account, ident: UUID, lock: bool = False) -> LearningSession:
    query = select(LearningSession).where(
        LearningSession.id == ident,
        LearningSession.owner_id == account.owner_id,
        LearningSession.student_id == pupil(account),
    )
    if lock:
        query = query.with_for_update()
    row = db.scalar(query)
    if row is None:
        raise HTTPException(404, "Nie znaleziono sesji.")
    return row


def start(db: Session, account: Account, request_id: UUID, skill: str) -> dict[str, Any]:
    student = pupil(account)
    profile_lock(db, account.owner_id, student)
    previous = db.get(LearningSession, request_id)
    if previous is not None:
        if (
            previous.owner_id != account.owner_id
            or previous.student_id != student
            or previous.content["requested_skill"] != skill
        ):
            raise HTTPException(409, "Identyfikator innej sesji.")
        return session_view(previous)
    grant = grant_for(db, account.owner_id, student)
    if skill != "AUTO" and skill not in grant.skills:
        raise HTTPException(403, "Temat nie jest udostępniony.")
    rows = history(db, account.owner_id, student)
    for row in rows:
        if row.status == "ACTIVE":
            if expired(row):
                row.status = "EXPIRED"
            else:
                return session_view(row)
    if sum(utc(r.created_at) > datetime.now(UTC) - timedelta(days=1) for r in rows) >= 20:
        raise HTTPException(429, "Dzienny limit sesji został osiągnięty.")
    db.flush()
    selected = choose(grant.skills, scores(rows)) if skill == "AUTO" else skill
    row = LearningSession(
        id=request_id,
        student_id=student,
        owner_id=account.owner_id,
        status="ACTIVE",
        version=1,
        catalog_hash=digest(),
        content={
            "requested_skill": skill,
            "tasks": [new_task(selected)],
            "events": {},
            "ai_pending": None,
        },
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return session_view(row)


def act(
    db: Session,
    account: Account,
    ident: UUID,
    request_id: UUID,
    version: int,
    action: str,
    answer: str,
) -> dict[str, Any]:
    row = owned(db, account, ident, True)
    data = deepcopy(row.content)
    fingerprint = sha256(f"{version}|{action}|{answer}".encode()).hexdigest()
    prior = data["events"].get(str(request_id))
    if prior is not None:
        if prior != fingerprint:
            raise HTTPException(409, "Ten identyfikator dotyczy innej operacji.")
        return session_view(row)
    if row.version != version:
        raise HTTPException(409, "Sesja zmieniła się w innej karcie. Odśwież ją.")
    if row.status != "ACTIVE" or expired(row):
        raise HTTPException(409, "Sesja została zakończona lub wygasła.")
    if action != "stop" and (row.catalog_hash != digest() or data.get("ai_pending")):
        raise HTTPException(409, "Sesja oczekuje na zakończenie operacji lub nowy program.")
    task = data["tasks"][-1]
    if action == "stop":
        row.status = "STOPPED"
    else:
        grant = grant_for(db, account.owner_id, pupil(account))
        if task["exercise"]["skill"] not in grant.skills:
            raise HTTPException(403, "Nauczyciel wycofał ten temat.")
        exercise = Exercise(**task["exercise"])
        if action == "next":
            if not task["finished"]:
                raise HTTPException(409, "Najpierw zakończ bieżące zadanie.")
            if len(data["tasks"]) >= MAX_TASKS:
                row.status = "COMPLETE"
            else:
                stats = scores(history(db, account.owner_id, pupil(account)))
                selected = (
                    choose(grant.skills, stats, exercise.skill)
                    if data["requested_skill"] == "AUTO"
                    else exercise.skill
                )
                data["tasks"].append(new_task(selected))
        elif task["finished"]:
            raise HTTPException(409, "Zadanie jest zakończone.")
        elif action == "hint":
            if len(task["hints"]) >= 3:
                raise HTTPException(409, "Wszystkie wskazówki są już widoczne.")
            task["hints"].append(next(h for h in exercise.hints if h not in task["hints"]))
        elif action == "skip":
            task["finished"], task["grade"] = True, "SKIPPED"
        elif action == "answer":
            result = grade(exercise, answer)
            task["answers"].append({"text": answer, "grade": result})
            task["grade"] = result
            task["finished"] = result == "CORRECT" or len(task["answers"]) >= 3
        else:
            raise HTTPException(400, "Nieznana operacja.")
    data["events"][str(request_id)] = fingerprint
    if len(data["events"]) > 50:
        raise HTTPException(409, "Osiągnięto limit kroków sesji.")
    row.content = data
    row.version += 1
    db.commit()
    db.refresh(row)
    return session_view(row)

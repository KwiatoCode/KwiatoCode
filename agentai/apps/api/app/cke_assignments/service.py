from datetime import UTC, datetime, timedelta
from hashlib import sha256
import json
from typing import Any
from uuid import UUID
from fastapi import HTTPException
from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.auth.models import Account
from app.cke_bank.catalog import asset, catalog
from app.cke_bank.service import get_set
from app.db.models import GeneratedArtifact, StudentProfile
from app.students.service import ensure_active_owner
from app.tutoring.models import TeachingGrant
from app.tutoring.service import pupil
from app.cke_assignments.models import SCHEMA, Action, Assign, Grade, ResponseState, Stored, normalized

STATES = {"ASSIGNED": "DRAFT", "IN_PROGRESS": "DRAFT", "SUBMITTED": "REQUIRES_REVIEW", "GRADED": "READY"}


def fingerprint(value: Any) -> str:
    return sha256(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def stored(row: GeneratedArtifact) -> Stored:
    if not isinstance(row.content, dict) or row.content.get("schema_version") != SCHEMA:
        raise HTTPException(404, "Nie znaleziono przydzielonego zestawu.")
    try:
        value = Stored.model_validate_json(json.dumps(row.content))
        if row.student_id is None or row.status != STATES[value.state]:
            raise ValueError("Invalid storage state")
        return value
    except ValueError:
        raise HTTPException(503, "Zapis zestawu wymaga sprawdzenia integralności.") from None


def owned(db: Session, owner: UUID, ident: UUID, student: UUID | None = None, lock: bool = False) -> GeneratedArtifact:
    ensure_active_owner(db, owner)
    query = select(GeneratedArtifact).where(GeneratedArtifact.id == ident, GeneratedArtifact.owner_id == owner)
    if student is not None:
        query = query.where(GeneratedArtifact.student_id == student)
    row = db.scalar(query.with_for_update() if lock else query)
    if row is None:
        raise HTTPException(404, "Nie znaleziono przydzielonego zestawu.")
    stored(row)
    return row


def learner_owned(db: Session, account: Account, ident: UUID, lock: bool = False) -> GeneratedArtifact:
    return owned(db, account.owner_id, ident, pupil(account), lock)


def summary(row: GeneratedArtifact, data: Stored) -> dict[str, Any]:
    return {"id": str(row.id), "title": row.title, "state": data.state, "version": data.version,
            "created_at": row.created_at.isoformat(), "due_date": data.due_date,
            "task_count": len(data.rules), "answered_count": sum(bool(a.answer) for a in data.responses.values()),
            "max_points": sum(r.max_points for r in data.rules),
            "points": sum(m.points for m in data.marks) if data.state == "GRADED" else None,
            "submitted_at": data.submitted_at, "graded_at": data.graded_at}


def view(row: GeneratedArtifact, teacher: bool = False) -> dict[str, Any]:
    data = stored(row)
    docs = {d.id: d for d in data.snapshot.documents}
    tasks = []
    for task, rule in zip(data.snapshot.tasks, data.rules):
        answer = data.responses[task.id]
        mark = next((m for m in data.marks if m.task_id == task.id), None)
        doc = docs[task.document_id]
        item = {"id": task.id, "number": task.number, "document_id": doc.id, "source_title": doc.title,
                "page_start": task.page_start, "page_end": task.page_end,
                "allowed_pages": list(range(max(1, task.page_start - 1), task.page_end + 1)),
                "max_points": rule.max_points, "topics": rule.topics,
                "statement": rule.statement, "mode": rule.mode,
                "answer": answer.answer, "saved_at": answer.saved_at,
                "hints": [rule.hints[i] for i in answer.hints], "hint_count": len(rule.hints),
                "checks": answer.checks, "check_result": answer.check_result,
                "points": mark.points if mark else None, "feedback": mark.feedback if mark else "",
                "solution": rule.solution if data.state == "GRADED" else ""}
        tasks.append(item)
    result = {"schema_version": "cke-assignment-view-v1", "audience": "teacher" if teacher else "student",
              **summary(row, data), "instructions": data.instructions, "tasks": tasks,
              "feedback": data.feedback, "ai_enabled": data.ai_enabled,
              "ai_status": data.ai_status, "ai_pending": data.ai_pending is not None,
              "math_status": "NOT_EVALUATED"}
    if teacher:
        result.update({"student_id": str(row.student_id), "set_id": str(data.set_id),
                       "rules": [r.model_dump() for r in data.rules]})
    return result


def create(db: Session, owner: UUID, request: Assign) -> tuple[dict[str, Any], bool]:
    ensure_active_owner(db, owner)
    digest = fingerprint(request.model_dump(mode="json"))
    previous = db.get(GeneratedArtifact, request.request_id)
    if previous is not None:
        if previous.owner_id != owner or previous.content.get("schema_version") != SCHEMA or stored(previous).assign_hash != digest:
            raise HTTPException(409, "Identyfikator jest związany z innym przydziałem.")
        return view(previous, True), False
    student = db.scalar(select(StudentProfile).where(StudentProfile.id == request.student_id, StudentProfile.owner_id == owner))
    account = db.scalar(select(Account).where(Account.student_id == request.student_id,
        Account.owner_id == owner, Account.role == "STUDENT", Account.active.is_(True)))
    if student is None or account is None:
        raise HTTPException(422, "Uczeń musi mieć własny profil i aktywne konto do logowania.")
    source = get_set(db, owner, request.set_id)
    if source.status != "READY" or source.review_hash != request.expected_hash:
        raise HTTPException(409, "Zatwierdź aktualny zestaw źródłowy.")
    current, catalog_hash = catalog()
    if source.content.snapshot.catalog_hash != catalog_hash:
        raise HTTPException(409, "Wydanie źródeł zmieniło się. Przygotuj nowy zestaw.")
    if [r.task_id for r in request.rules] != [t.id for t in source.content.snapshot.tasks]:
        raise HTTPException(422, "Sprawdź reguły wszystkich zadań i ich kolejność.")
    if any(not set(r.topics) <= set(current.topics) for r in request.rules):
        raise HTTPException(422, "Nieznany temat powtórki.")
    if request.ai_enabled:
        grant = db.get(TeachingGrant, request.student_id)
        if grant is None or grant.owner_id != owner or min(grant.session_limit_grosz, grant.month_limit_grosz) <= 0:
            raise HTTPException(422, "Najpierw ustal istniejący budżet ucznia w Programie nauki.")
        if any(not r.statement or not r.hints for r in request.rules):
            raise HTTPException(422, "AI wymaga sprawdzonej treści i wskazówek do każdego zadania.")
    data = Stored(version=1, state="ASSIGNED", set_id=request.set_id, source_hash=source.review_hash,
        assign_hash=digest, snapshot=source.content.snapshot, instructions=request.instructions,
        due_date=request.due_date, rules=request.rules, ai_enabled=request.ai_enabled,
        responses={r.task_id: ResponseState() for r in request.rules})
    row = GeneratedArtifact(id=request.request_id, owner_id=owner, student_id=request.student_id,
        title=source.title, status="DRAFT", content=data.model_dump(mode="json"))
    db.add(row)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        if db.get(GeneratedArtifact, request.request_id) is None:
            raise HTTPException(409, "Nie potwierdzono przydzielenia.") from None
        return create(db, owner, request)
    db.refresh(row)
    return view(row, True), True


def save(db: Session, row: GeneratedArtifact, data: Stored) -> None:
    previous = row.content
    data.version += 1
    checked = Stored.model_validate_json(data.model_dump_json())
    changed = db.execute(update(GeneratedArtifact).where(GeneratedArtifact.id == row.id,
        GeneratedArtifact.owner_id == row.owner_id, GeneratedArtifact.content == previous)
        .values(content=checked.model_dump(mode="json"), status=STATES[checked.state])
        .execution_options(synchronize_session=False))
    if changed.rowcount != 1:  # type: ignore[attr-defined]
        db.rollback()
        raise HTTPException(409, "Zestaw zmienił się w innej karcie. Odśwież przed zapisem.")
    db.commit()
    db.refresh(row)


def check_operation(data: Stored, request: Action | Grade) -> bool:
    key, digest = str(request.request_id), fingerprint(request.model_dump(mode="json"))
    if key in data.operations:
        if data.operations[key] != digest:
            raise HTTPException(409, "Identyfikator innej operacji.")
        return True
    if request.version != data.version:
        raise HTTPException(409, "Stan zmienił się lub trwa wskazówka AI. Odśwież zestaw.")
    if len(data.operations) >= 1000:
        raise HTTPException(429, "Limit zapisów tego przydziału. Skontaktuj się z nauczycielem.")
    data.operations[key] = digest
    return False


def act(db: Session, account: Account, ident: UUID, request: Action) -> dict[str, Any]:
    row = learner_owned(db, account, ident, True)
    data = stored(row)
    if check_operation(data, request):
        return view(row)
    if data.state not in {"ASSIGNED", "IN_PROGRESS"}:
        raise HTTPException(409, "Zestaw został już oddany. Odpowiedzi są zamknięte.")
    if request.action != "answer" and request.answer or request.action != "ai_hint" and request.confirm_paid:
        raise HTTPException(422, "Nieprawidłowe dane operacji.")
    if request.action == "submit":
        if request.task_id is not None:
            raise HTTPException(422, "Oddanie dotyczy całego zestawu.")
        data.state = "SUBMITTED"
        data.submitted_at = datetime.now(UTC)
    else:
        rule = next((r for r in data.rules if r.task_id == request.task_id), None)
        if rule is None:
            raise HTTPException(422, "Nieznane zadanie.")
        answer = data.responses[rule.task_id]
        if data.ai_pending and request.action != "answer":
            raise HTTPException(409, "Trwa wybór wskazówki AI. Zapis i oddanie nadal są dostępne.")
        if request.action == "answer":
            answer.answer = request.answer
            answer.saved_at = datetime.now(UTC)
            answer.check_result = "NOT_CHECKED"
        elif request.action == "hint":
            available = [i for i in range(len(rule.hints)) if i not in answer.hints]
            if not available:
                raise HTTPException(409, "Brak kolejnej wskazówki.")
            answer.hints.append(available[0])
        elif request.action == "check":
            if rule.mode == "MANUAL" or not answer.answer or answer.checks >= 3:
                raise HTTPException(409, "Brak sprawdzonego klucza, odpowiedzi lub wolnej próby.")
            try:
                answer.check_result = "MATCH" if normalized(rule.mode, answer.answer) == normalized(rule.mode, rule.expected) else "NO_MATCH"
            except ValueError:
                answer.check_result = "UNRECOGNIZED"
            answer.checks += 1
        else:
            raise HTTPException(422, "Użyj osobnej operacji AI.")
        data.state = "IN_PROGRESS"
    save(db, row, data)
    return view(row)


def grade(db: Session, owner: UUID, ident: UUID, request: Grade) -> dict[str, Any]:
    row = owned(db, owner, ident, lock=True)
    data = stored(row)
    if check_operation(data, request):
        return view(row, True)
    if data.state != "SUBMITTED":
        raise HTTPException(409, "Oceń dopiero oddany zestaw; opublikowane wyniki są niezmienne.")
    if [m.task_id for m in request.marks] != [r.task_id for r in data.rules] or any(m.points > r.max_points for m, r in zip(request.marks, data.rules)):
        raise HTTPException(422, "Sprawdź punkty wszystkich zadań.")
    data.marks, data.feedback = request.marks, request.feedback
    data.state, data.graded_at = "GRADED", datetime.now(UTC)
    save(db, row, data)
    return view(row, True)


def listing(db: Session, owner: UUID, student: UUID | None, offset: int, state: str = "", teacher: bool = False) -> dict[str, Any]:
    ensure_active_owner(db, owner)
    filters = [GeneratedArtifact.owner_id == owner, GeneratedArtifact.content["schema_version"].as_string() == SCHEMA]
    if student is not None:
        filters.append(GeneratedArtifact.student_id == student)
    if state:
        filters.append(GeneratedArtifact.content["state"].as_string() == state)
    rows = db.scalars(select(GeneratedArtifact).where(*filters).order_by(
        GeneratedArtifact.created_at.desc(), GeneratedArtifact.id.desc()).offset(offset).limit(20)).all()
    items = [summary(r, stored(r)) for r in rows]
    if teacher:
        for item, row in zip(items, rows):
            profile = db.get(StudentProfile, row.student_id)
            item["student_label"] = profile.pseudonym if profile else "Uczeń"
    return {"schema_version": "cke-assignment-list-v1", "audience": "teacher" if teacher else "student", "items": items,
            "total": db.scalar(select(func.count()).select_from(GeneratedArtifact).where(*filters)) or 0,
            "offset": offset, "limit": 20}


def progress(db: Session, owner: UUID, student: UUID) -> dict[str, Any]:
    ensure_active_owner(db, owner)
    rows = db.scalars(select(GeneratedArtifact).where(GeneratedArtifact.owner_id == owner,
        GeneratedArtifact.student_id == student, GeneratedArtifact.content["schema_version"].as_string() == SCHEMA)
        .order_by(GeneratedArtifact.created_at.desc(), GeneratedArtifact.id.desc()).limit(200)).all()
    totals = {s: 0 for s in STATES}
    topics: dict[str, dict[str, Any]] = {}
    weak_dates: dict[str, datetime] = {}
    for row in rows:
        data = stored(row)
        totals[data.state] += 1
        if data.state != "GRADED":
            continue
        for rule, mark in zip(data.rules, data.marks):
            for topic in rule.topics or ["Temat do omówienia z nauczycielem"]:
                item = topics.setdefault(topic, {"topic": topic, "points": 0, "max_points": 0, "tasks": 0, "assisted": 0,
                    "assignment_id": str(row.id), "task_id": rule.task_id})
                if mark.points < rule.max_points and topic not in weak_dates:
                    assert data.graded_at is not None
                    weak_dates[topic] = data.graded_at
                    item["assignment_id"], item["task_id"] = str(row.id), rule.task_id
                item["points"] += mark.points
                item["max_points"] += rule.max_points
                item["tasks"] += 1
                item["assisted"] += bool(data.responses[rule.task_id].hints)
    ordered = sorted(topics.values(), key=lambda i: (i["points"] / i["max_points"], -i["tasks"], i["topic"]))
    plan = [{**i, "due_date": (weak_dates[i["topic"]].date() + timedelta(days=n + 1)).isoformat(),
        "instruction": "Przeczytaj informację zwrotną, rozwiąż ponownie na kartce i porównaj z omówieniem nauczyciela."}
        for n, i in enumerate([t for t in ordered if t["points"] < t["max_points"]][:3])]
    return {"schema_version": "cke-progress-v1", "totals": totals, "topics": ordered,
            "plan": plan, "window": 200, "sample_size": len(rows)}


def page_image(db: Session, account: Account, ident: UUID, task_id: str, page: int) -> bytes:
    row = learner_owned(db, account, ident)
    data = stored(row)
    task = next((t for t in data.snapshot.tasks if t.id == task_id), None)
    if task is None or page not in range(max(1, task.page_start - 1), task.page_end + 1):
        raise HTTPException(404, "Strona nie należy do przydzielonego zadania.")
    _, current_hash = catalog()
    if current_hash != data.snapshot.catalog_hash:
        raise HTTPException(409, "Wydanie źródeł jest niedostępne. Zgłoś to nauczycielowi.")
    return asset(task.document_id, page)

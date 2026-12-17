import json
from uuid import UUID, uuid4
import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session
from test_internet_auth import internet as internet, password_hash as password_hash, sign_in
from test_cke_bank import bank as bank, payload
from test_learning import reply
from app.auth.models import Account
from app.cke_assignments.models import normalized
from app.db.models import AICall, GeneratedArtifact, StudentProfile
from app.tutoring.models import TeachingGrant
from app.tutoring.curriculum import digest
from app.ai_live.config import LivePolicy


@pytest.fixture
def prepared(internet, bank):
    c = internet
    assert sign_in(c).status_code == 200
    source = c.post("/cke-bank/sets", json=payload(c, bank, [t["id"] for t in bank[1]["tasks"][:2]])).json()
    source = c.post(f"/cke-bank/sets/{source['id']}/approve", json={"confirmed": True, "expected_hash": source["review_hash"]}).json()
    student = c.get("/cke-work/teacher/students").json()["items"][0]["id"]
    rules = [{"task_id": t["id"], "max_points": i + 1, "mode": "NUMBER" if i == 0 else "MANUAL",
        "expected": "1/2" if i == 0 else "", "key_reviewed": i == 0, "statement": "Oblicz połowę jedności.",
        "hints": ["Pierwsza wskazówka", "Druga wskazówka", "PRIVATE_LAST_HINT"],
        "solution": "PRIVATE_TEACHER_SOLUTION", "topics": ["Równania i nierówności"]}
        for i, t in enumerate(source["content"]["snapshot"]["tasks"])]
    request = {"request_id": str(uuid4()), "set_id": source["id"], "student_id": student,
        "expected_hash": source["review_hash"], "rules": rules, "confirm_review": True,
        "instructions": "Zapisz tok rozumowania.", "ai_enabled": False}
    return c, request


def assigned(prepared):
    c, request = prepared
    r = c.post("/cke-work/teacher/assignments", json=request)
    assert r.status_code == 201, r.text
    assert sign_in(c, "learner").status_code == 200
    result = c.get("/cke-work/learner/assignments/" + r.json()["id"])
    assert result.status_code == 200
    return c, result.json()


def action(c, row, kind, task=0, **kwargs):
    body = {"request_id": str(uuid4()), "version": row["version"], "action": kind,
            "task_id": None if kind == "submit" else row["tasks"][task]["id"], **kwargs}
    return c.post(f"/cke-work/learner/assignments/{row['id']}/actions", json=body)


def test_assignment_requires_exact_review_and_is_idempotent(prepared):
    c, body = prepared
    for patch in [{"confirm_review": False}, {"confirm_review": 1}, {"owner_id": str(uuid4())},
                  {"rules": body["rules"][:1]}, {"student_id": str(uuid4())},
                  {"rules": [{**body["rules"][0], "key_reviewed": False}, body["rules"][1]]}]:
        assert c.post("/cke-work/teacher/assignments", json={**body, **patch}).status_code == 422
    r = c.post("/cke-work/teacher/assignments", json=body)
    assert r.status_code == 201
    assert c.post("/cke-work/teacher/assignments", json=body).json() == r.json()
    assert c.post("/cke-work/teacher/assignments", json={**body, "instructions": "changed"}).status_code == 409
    assert c.get("/materials").json()["total"] == 0
    assert c.get("/cke-bank/sets").json()["total"] == 1


def test_student_projection_and_page_scope(prepared):
    c, row = assigned(prepared)
    raw = json.dumps(row)
    for secret in ["expected", "key_reviewed", "PRIVATE_LAST_HINT", "PRIVATE_TEACHER_SOLUTION", "rules", "source_hash", "student_id"]:
        assert secret not in raw
    assert row["math_status"] == "NOT_EVALUATED"
    task = row["tasks"][0]
    assert c.get(f"/cke-work/learner/assignments/{row['id']}/pages/{task['id']}/2").status_code == 200
    assert c.get(f"/cke-work/learner/assignments/{row['id']}/pages/{task['id']}/3").status_code == 404
    assert c.get(f"/cke-work/learner/assignments/{row['id']}/pages/{'0'*64}/1").status_code == 404
    assert c.get("/cke-work/teacher/assignments").status_code == 403
    assert c.get("/cke-bank/catalog").status_code == 403


def test_save_resume_conflict_hints_check_submit_grade_and_plan(prepared):
    c, row = assigned(prepared)
    original = row
    request = {"request_id": str(uuid4()), "version": row["version"], "action": "answer",
               "task_id": row["tasks"][0]["id"], "answer": "0,5"}
    url = f"/cke-work/learner/assignments/{row['id']}"
    r = c.post(url + "/actions", json=request)
    assert r.status_code == 200
    row = r.json()
    assert c.post(url + "/actions", json=request).json() == row
    assert action(c, original, "answer", answer="stale").status_code == 409
    assert c.get(url).json()["tasks"][0]["answer"] == "0,5"
    row = action(c, row, "check").json()
    assert row["tasks"][0]["check_result"] == "MATCH" and row["points"] is None
    row = action(c, row, "hint").json()
    assert row["tasks"][0]["hints"] == ["Pierwsza wskazówka"]
    row = action(c, row, "answer", task=1, answer="Mój tok rozumowania").json()
    row = action(c, row, "submit").json()
    assert row["state"] == "SUBMITTED"
    assert action(c, row, "answer", answer="changed").status_code == 409
    assert sign_in(c).status_code == 200
    marks = [{"task_id": t["id"], "points": 1 if i == 0 else 0, "feedback": "Przejrzyj rozwiązanie"} for i, t in enumerate(row["tasks"])]
    request = {"request_id": str(uuid4()), "version": row["version"], "marks": marks, "feedback": "Powtórz temat.", "confirm_review": True}
    grade_url = f"/cke-work/teacher/assignments/{row['id']}/grade"
    assert c.post(grade_url, json={**request, "marks": [{**marks[0], "points": 20}, marks[1]]}).status_code == 422
    result = c.post(grade_url, json=request)
    assert result.status_code == 200, result.text
    assert c.post(grade_url, json=request).json() == result.json()
    assert sign_in(c, "learner").status_code == 200
    graded = c.get(url).json()
    assert graded["state"] == "GRADED" and graded["points"] == 1 and graded["max_points"] == 3
    assert graded["tasks"][0]["solution"] == "PRIVATE_TEACHER_SOLUTION"
    progress = c.get("/cke-work/learner/progress").json()
    assert progress["totals"]["GRADED"] == 1
    assert progress["topics"][0]["points"] == 1 and progress["topics"][0]["assisted"] == 1
    assert progress["plan"][0]["assignment_id"] == row["id"]
    assert progress["plan"][0]["task_id"] == row["tasks"][1]["id"]
    from datetime import datetime, timedelta
    assert progress["plan"][0]["due_date"] == (datetime.fromisoformat(graded["graded_at"]).date() + timedelta(days=1)).isoformat()


def test_cross_student_and_cross_owner_are_denied(prepared, db_engine, password_hash):
    c, row = assigned(prepared)
    with Session(db_engine) as db:
        learner = db.scalar(select(Account).where(Account.username == "learner"))
        profile = StudentProfile(owner_id=learner.owner_id, pseudonym="Second", exam_year=2027)
        db.add(profile)
        db.flush()
        db.add(Account(username="second", password_hash=password_hash, role="STUDENT", owner_id=learner.owner_id,
            student_id=profile.id, active=True, must_change_password=False))
        other = db.scalar(select(Account).where(Account.username == "initial"))
        other.must_change_password = False
        db.commit()
    assert sign_in(c, "second").status_code == 200
    assert c.get("/cke-work/learner/assignments").json()["total"] == 0
    assert c.get(f"/cke-work/learner/assignments/{row['id']}").status_code == 404
    assert action(c, row, "submit").status_code == 404
    assert sign_in(c, "initial").status_code == 200
    assert c.get(f"/cke-work/teacher/assignments/{row['id']}").status_code == 404
    assert c.get("/cke-work/teacher/assignments").json()["total"] == 0


@pytest.mark.parametrize("mode,value,expected", [("NUMBER", "0,5", "1/2"), ("NUMBER", "-2/-4", "1/2"),
    ("NUMBER", "1/0", None), ("NUMBER", "sqrt(2)", None), ("NUMBER", "__import__('os')", None),
    ("CHOICE", " a ", "A"), ("CHOICE", "AB", None), ("TRUE_FALSE", "P F", "PF")])
def test_exact_checker_never_evaluates_code(mode, value, expected):
    if expected is None:
        with pytest.raises(ValueError):
            normalized(mode, value)
    else:
        assert normalized(mode, value) == expected


@pytest.fixture
def ai_assignment(prepared, db_engine, monkeypatch):
    c, body = prepared
    with Session(db_engine) as db:
        student = db.get(StudentProfile, UUID(body["student_id"]))
        db.add(TeachingGrant(student_id=student.id, owner_id=student.owner_id, version=1, catalog_hash=digest(),
            skills=["linear"], session_limit_grosz=100, month_limit_grosz=1000))
        db.commit()
    policy = LivePolicy(enabled=True, model="test-model", input_grosz_per_million=1000,
        output_grosz_per_million=1000, operation_limit_grosz=100, day_limit_grosz=1000, month_limit_grosz=10000)
    monkeypatch.setattr("app.cke_assignments.ai.read_live_policy", lambda: policy)
    monkeypatch.setattr("app.cke_assignments.ai.read_key", lambda: "not-a-real-key")
    body["ai_enabled"] = True
    client, row = assigned((c, body))
    return client, row, policy


def test_ai_reservation_privacy_replay_and_shared_totals(ai_assignment, db_engine, monkeypatch):
    c, row, policy = ai_assignment
    seen = []
    def send(key, body, timeout):
        with Session(db_engine) as db:
            call = db.scalar(select(AICall).where(AICall.difficulty == "CK"))
            assert call.state == "PENDING" and call.counted_grosz == policy.reserve()
            saved = db.get(GeneratedArtifact, UUID(row["id"]))
            assert saved.content["ai_pending"] == str(call.id)
        payload = json.loads(body)
        assert payload["store"] is False and payload["tools"] == []
        for marker in ["Private TEST", "PRIVATE_TEACHER_SOLUTION", "expected", "student_id", "0,5"]:
            assert marker not in body.decode()
        seen.append(1)
        return reply(0)
    monkeypatch.setattr("app.cke_assignments.ai.send_response", send)
    request = {"request_id": str(uuid4()), "version": row["version"], "action": "ai_hint",
        "task_id": row["tasks"][0]["id"], "confirm_paid": True}
    url = f"/cke-work/learner/assignments/{row['id']}/actions"
    result = c.post(url, json=request)
    assert result.status_code == 200, result.text
    assert result.json()["ai_status"] == "COMPLETE" and seen == [1]
    assert c.post(url, json=request).json() == result.json() and seen == [1]
    assert sign_in(c).status_code == 200
    detail = c.get(f"/cke-work/teacher/assignments/{row['id']}").json()
    assert len(detail["ai_calls"]) == 1 and detail["ai_calls"][0]["counted_grosz"] == 1
    with Session(db_engine) as db:
        from app.ai_live.accounting import recent, totals
        call = db.scalar(select(AICall))
        assert recent(db, call.owner_id) == []
        assert totals(db, call.owner_id)[:2] == (1, 1)


def test_ai_unknown_holds_cost_but_does_not_block_submission(ai_assignment, db_engine, monkeypatch):
    c, row, policy = ai_assignment
    attempts = []
    def fail(*args):
        attempts.append(1)
        raise TimeoutError()
    monkeypatch.setattr("app.cke_assignments.ai.send_response", fail)
    result = action(c, row, "ai_hint", confirm_paid=True).json()
    assert result["ai_status"] == "UNKNOWN" and not result["ai_pending"]
    assert action(c, result, "ai_hint", confirm_paid=True).status_code == 409
    assert attempts == [1]
    assert action(c, result, "submit").json()["state"] == "SUBMITTED"
    with Session(db_engine) as db:
        call = db.scalar(select(AICall))
        assert call.state == "UNKNOWN" and call.counted_grosz == policy.reserve()


def test_ai_budget_denied_before_transport(ai_assignment, db_engine, monkeypatch):
    c, row, _ = ai_assignment
    with Session(db_engine) as db:
        grant = db.scalar(select(TeachingGrant))
        grant.session_limit_grosz = 1
        db.commit()
    monkeypatch.setattr("app.cke_assignments.ai.send_response", lambda *a: pytest.fail("Provider must not be called"))
    assert action(c, row, "ai_hint", confirm_paid=True).status_code == 429
    with Session(db_engine) as db:
        assert db.scalar(select(AICall)) is None


def test_ai_forged_selection_never_becomes_math_or_hint(ai_assignment, monkeypatch):
    c, row, _ = ai_assignment
    monkeypatch.setattr("app.cke_assignments.ai.send_response", lambda *a: reply(99))
    result = action(c, row, "ai_hint", confirm_paid=True).json()
    assert result["ai_status"] == "FAILED" and result["tasks"][0]["hints"] == []
    assert result["math_status"] == "NOT_EVALUATED" and result["points"] is None


def test_rejected_query_owner_injection_and_unrecognized_answer(prepared):
    c, row = assigned(prepared)
    assert c.get("/cke-work/learner/assignments?student=" + str(uuid4())).status_code == 400
    row = action(c, row, "answer", answer="sqrt(2)").json()
    row = action(c, row, "check").json()
    assert row["tasks"][0]["check_result"] == "UNRECOGNIZED"
    for _ in range(2):
        row = action(c, row, "check").json()
    assert action(c, row, "check").status_code == 409

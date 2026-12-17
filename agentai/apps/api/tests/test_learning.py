from dataclasses import replace
from fractions import Fraction
from uuid import UUID, uuid4
from datetime import UTC, datetime, timedelta
import json
import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session
from test_internet_auth import internet as internet, password_hash as password_hash, sign_in
from app.auth.models import Account
from app.tutoring.curriculum import SKILLS, AREAS, generate, grade, verifies, digest
from app.tutoring.models import LearningSession, TeachingGrant, TutorCall
from app.ai_live.config import LivePolicy
from app.ai_live.wire import ProviderReply


@pytest.mark.parametrize("skill", list(SKILLS))
def test_all_generators_independently_verified(skill):
    for seed in range(50):
        exercise = generate(skill, seed)
        assert verifies(skill, exercise.parameters, [Fraction(v) for v in exercise.expected])
        response = ";".join(exercise.expected)
        if skill == "inequality":
            response = ("x>=" if exercise.parameters["a"] > 0 else "x<=") + response
        assert grade(exercise, response) == "CORRECT"
        assert (
            grade(replace(exercise, expected=("999",)), response) == "CORRECT"
        )  # stored answer cannot determine grade
        assert grade(exercise, "__import__('os').system('anything')") == "UNRECOGNIZED"
        assert grade(exercise, "") == "UNANSWERED"
        wrong = "999999" if skill != "inequality" else "x>=999999"
        assert grade(exercise, wrong) == "INCORRECT"


def test_curriculum_explicit_scope_and_parsers():
    assert set(a for a, _ in SKILLS.values()) == set(AREAS) and len(SKILLS) == 29
    e = generate("quadratic", 2)
    assert grade(e, ";".join(reversed(e.expected))) == "CORRECT"
    assert grade(e, e.expected[0] + ";" + e.expected[0]) == "INCORRECT"
    assert grade(generate("linear", 2), "1/0") == "UNRECOGNIZED"
    assert grade(generate("linear", 2), "1" * 301) == "UNRECOGNIZED"
    e = generate("inequality", 3)
    sign = "x<=" if e.parameters["a"] > 0 else "x>="
    assert grade(e, sign + e.expected[0]) == "INCORRECT"


@pytest.fixture
def learning(internet, db_engine):
    sign_in(internet)
    student = internet.get("/students").json()["items"][0]["id"]
    response = internet.put(
        f"/tutoring/students/{student}",
        json={
            "version": 0,
            "catalog_hash": digest(),
            "skills": ["linear", "fraction"],
            "confirm_review": True,
            "session_limit_grosz": 100,
            "month_limit_grosz": 1000,
        },
    )
    assert response.status_code == 200, response.text
    sign_in(internet, "learner")
    return internet, student


def begin(client, skill="linear"):
    response = client.post("/learning/sessions", json={"request_id": str(uuid4()), "skill": skill})
    assert response.status_code == 200, response.text
    return response.json()


def action(client, row, kind, answer="", request_id=None):
    return client.post(
        f"/learning/sessions/{row['id']}/actions",
        json={
            "request_id": str(request_id or uuid4()),
            "version": row["version"],
            "action": kind,
            "answer": answer,
        },
    )


def expected(db_engine, ident):
    with Session(db_engine) as db:
        exercise = db.get(LearningSession, UUID(ident)).content["tasks"][-1]["exercise"]
        return ";".join(exercise["expected"])


def test_unapproved_and_cross_role(internet):
    sign_in(internet, "learner")
    assert internet.get("/learning/home").json()["skills"] == []
    assert internet.post("/learning/sessions", json={"request_id": str(uuid4())}).status_code == 409
    assert internet.get("/tutoring/catalog").status_code == 403
    sign_in(internet)
    assert internet.get("/learning/home").status_code == 403


def test_lesson_answer_resume_and_progress(learning, db_engine):
    c, student = learning
    row = begin(c)
    assert row["task"]["solution"] is None and "expected" not in json.dumps(row)
    row = action(c, row, "answer", expected(db_engine, row["id"])).json()
    assert row["task"]["grade"] == "CORRECT" and row["task"]["solution"]
    row = action(c, row, "next").json()
    assert row["number"] == 2 and row["task"]["answers"] == []
    resumed = c.get(f"/learning/sessions/{row['id']}").json()
    assert resumed == row
    row = action(c, row, "hint").json()
    row = action(c, row, "answer", expected(db_engine, row["id"])).json()
    row = action(c, row, "stop").json()
    assert row["status"] == "STOPPED"
    stats = c.get("/learning/home").json()["progress"]["linear"]
    assert stats == {"attempted": 2, "correct": 2, "independent": 1}
    sign_in(c)
    assert c.get(f"/tutoring/students/{student}").json()["progress"]["linear"] == stats


def test_idempotency_and_two_tabs(learning):
    c, _ = learning
    row = begin(c)
    ident = uuid4()
    first = action(c, row, "hint", request_id=ident)
    repeat = action(c, row, "hint", request_id=ident)
    assert first.status_code == repeat.status_code == 200 and first.json() == repeat.json()
    assert action(c, row, "skip", request_id=ident).status_code == 409
    assert action(c, row, "skip").status_code == 409
    assert begin(c)["id"] == row["id"]


def test_attempt_limit_no_premature_solution(learning):
    c, _ = learning
    row = begin(c)
    for index in range(3):
        row = action(c, row, "answer", "tekst zamiast liczby").json()
        assert row["task"]["grade"] == "UNRECOGNIZED"
        assert row["task"]["finished"] == (index == 2)
    assert row["task"]["solution"]
    assert action(c, row, "answer", "2").status_code == 409


def test_session_five_tasks_and_stop(learning):
    c, _ = learning
    row = begin(c, "AUTO")
    for index in range(5):
        assert row["number"] == index + 1
        row = action(c, row, "skip").json()
        row = action(c, row, "next").json()
    assert row["status"] == "COMPLETE" and len(row["summary"]) == 5
    assert action(c, row, "hint").status_code == 409


def test_revoke_program_and_stale_catalogue(learning, db_engine):
    c, student = learning
    row = begin(c)
    with Session(db_engine) as db:
        grant = db.get(TeachingGrant, UUID(student))
        grant.skills = []
        db.commit()
    assert action(c, row, "answer", "1").status_code == 409
    assert action(c, row, "stop").status_code == 200
    assert c.post("/learning/sessions", json={"request_id": str(uuid4())}).status_code == 409


def test_foreign_session_and_owner(learning, db_engine, password_hash):
    c, student = learning
    row = begin(c)
    with Session(db_engine) as db:
        account = db.scalar(select(Account).where(Account.username == "initial"))
        account.must_change_password = False
        db.commit()
    sign_in(c, "initial")
    assert c.get(f"/tutoring/students/{student}").status_code == 404
    assert c.get(f"/learning/sessions/{row['id']}").status_code == 403
    sign_in(c, "learner")
    assert c.get(f"/learning/sessions/{uuid4()}").status_code == 404


def test_session_expiry(learning, db_engine):
    c, _ = learning
    row = begin(c)
    with Session(db_engine) as db:
        db.get(LearningSession, UUID(row["id"])).created_at = datetime.now(UTC) - timedelta(hours=2)
        db.commit()
    assert c.get(f"/learning/sessions/{row['id']}").json()["status"] == "EXPIRED"
    assert action(c, row, "hint").status_code == 409
    assert begin(c)["id"] != row["id"]


@pytest.fixture
def provider(monkeypatch):
    policy = LivePolicy(
        enabled=True,
        model="test-model",
        input_grosz_per_million=1000,
        output_grosz_per_million=1000,
        operation_limit_grosz=100,
        day_limit_grosz=1000,
        month_limit_grosz=10000,
    )
    monkeypatch.setattr("app.tutoring.ai.read_live_policy", lambda: policy)
    monkeypatch.setattr("app.tutoring.ai.read_key", lambda: "test-key-never-sent")
    return policy


def reply(index=1):
    return ProviderReply(
        json.dumps(
            {
                "status": "completed",
                "usage": {"input_tokens": 100, "output_tokens": 20},
                "output": [
                    {
                        "type": "message",
                        "content": [
                            {"type": "output_text", "text": json.dumps({"hint_index": index})}
                        ],
                    }
                ],
            }
        ).encode(),
        200,
    )


def test_ai_reservation_precedes_call_and_replay(learning, db_engine, provider, monkeypatch):
    c, _ = learning
    row = begin(c)
    count = []

    def send(key, body, timeout):
        with Session(db_engine) as db:
            call = db.scalar(select(TutorCall))
            assert call.state == "PENDING" and call.counted_grosz == provider.reserve()
        payload = json.loads(body)
        assert payload["store"] is False and payload["tools"] == []
        assert "Private TEST" not in body.decode() and "owner_id" not in body.decode()
        count.append(1)
        return reply()

    monkeypatch.setattr("app.tutoring.ai.send_response", send)
    ident = uuid4()
    result = action(c, row, "ai_hint", request_id=ident)
    assert result.status_code == 200 and len(result.json()["task"]["hints"]) == 1
    assert action(c, row, "ai_hint", request_id=ident).status_code == 200 and len(count) == 1
    normal = action(c, result.json(), "hint").json()
    assert len(set(normal["task"]["hints"])) == 2


def test_unknown_ai_retains_reservation_no_retry(learning, db_engine, provider, monkeypatch):
    c, _ = learning
    row = begin(c)
    calls = []

    def fail(*args):
        calls.append(1)
        raise TimeoutError()

    monkeypatch.setattr("app.tutoring.ai.send_response", fail)
    result = action(c, row, "ai_hint").json()
    with Session(db_engine) as db:
        call = db.scalar(select(TutorCall))
        assert call.state == "UNKNOWN" and call.counted_grosz == provider.reserve()
    assert action(c, result, "ai_hint").status_code == 409 and len(calls) == 1
    assert action(c, result, "hint").status_code == 200


def test_budget_blocks_before_provider(learning, db_engine, provider, monkeypatch):
    c, student = learning
    row = begin(c)
    with Session(db_engine) as db:
        db.get(TeachingGrant, UUID(student)).session_limit_grosz = 1
        db.commit()
    monkeypatch.setattr(
        "app.tutoring.ai.send_response", lambda *_: pytest.fail("Paid call must not run")
    )
    assert action(c, row, "ai_hint").status_code == 429
    with Session(db_engine) as db:
        assert db.scalar(select(TutorCall)) is None


def test_model_cannot_inject_or_grade(learning, db_engine, provider, monkeypatch):
    c, _ = learning
    row = begin(c)
    monkeypatch.setattr("app.tutoring.ai.send_response", lambda *_: reply(999))
    result = action(c, row, "ai_hint").json()
    assert result["task"]["hints"] == [] and result["task"]["grade"] == "UNANSWERED"
    with Session(db_engine) as db:
        assert db.scalar(select(TutorCall)).state == "FAILED"


def test_known_mathematics_oracles():
    # Fixed expected values written independently from the generator.
    cases = {
        "fraction": "5/6",
        "percent": "6",
        "power": "1/4",
        "root": "6",
        "log": "4",
        "algebra": "25",
        "linear": "1/2",
        "function": "5",
        "arithmetic": "11",
        "geometric": "54",
        "trig": "3/5",
        "pythagoras": "10",
        "triangle": "3",
        "trapezoid": "14",
        "circle": "4",
        "coordinate": "10",
        "line": "2",
        "sphere": "32/3",
        "prism": "24",
        "cone": "4",
        "combination": "6",
        "probability": "2/5",
        "mean": "3",
        "median": "4",
        "optimize": "4",
    }
    for skill, expected_value in cases.items():
        assert verifies(skill, {"a": 2, "b": 3, "n": 4}, [Fraction(expected_value)]), skill
    assert verifies("quadratic", {"a": 2, "b": 3, "n": 4}, [Fraction(2), Fraction(3)])
    assert verifies("system", {"a": 2, "b": 3, "n": 4}, [Fraction(2), Fraction(3)])
    assert verifies("vertex", {"a": 2, "b": 3, "n": 4}, [Fraction(2), Fraction(3)])


def test_other_learner_cannot_read_or_write_session(learning, db_engine, password_hash):
    from app.db.models import StudentProfile

    c, _ = learning
    row = begin(c)
    with Session(db_engine) as db:
        first = db.scalar(select(Account).where(Account.username == "learner"))
        profile = StudentProfile(
            owner_id=first.owner_id, pseudonym="SECOND-SYNTHETIC", exam_year=2027
        )
        db.add(profile)
        db.flush()
        db.add(
            Account(
                username="second",
                password_hash=password_hash,
                role="STUDENT",
                owner_id=first.owner_id,
                student_id=profile.id,
                active=True,
                must_change_password=False,
            )
        )
        db.commit()
    sign_in(c, "second")
    assert c.get(f"/learning/sessions/{row['id']}").status_code == 404
    assert action(c, row, "answer", "1").status_code == 404
    assert c.get("/learning/home").json()["sessions"] == []


def test_teacher_review_and_version_are_required(learning):
    c, student = learning
    sign_in(c)
    base = {"version": 1, "catalog_hash": digest(), "skills": ["linear"], "confirm_review": True}
    assert (
        c.put(f"/tutoring/students/{student}", json={**base, "confirm_review": False}).status_code
        == 422
    )
    assert c.put(f"/tutoring/students/{student}", json={**base, "version": 0}).status_code == 409
    assert (
        c.put(f"/tutoring/students/{student}", json={**base, "catalog_hash": "0" * 64}).status_code
        == 409
    )
    assert (
        c.put(
            f"/tutoring/students/{student}", json={**base, "skills": ["made-up-topic"]}
        ).status_code
        == 422
    )
    assert c.put(f"/tutoring/students/{student}", json=base).status_code == 200


def test_tutor_costs_are_included_in_existing_owner_limits(
    learning, db_engine, provider, monkeypatch
):
    from app.ai_live.accounting import totals

    c, _ = learning
    row = begin(c)
    monkeypatch.setattr("app.tutoring.ai.send_response", lambda *_: reply())
    assert action(c, row, "ai_hint").status_code == 200
    with Session(db_engine) as db:
        owner = db.scalar(select(Account).where(Account.username == "learner")).owner_id
        call = db.scalar(select(TutorCall))
        assert totals(db, owner) == (call.counted_grosz, call.counted_grosz, 0)


def test_internet_global_budget_counts_both_owners_and_ledgers(
    learning, db_engine, provider, monkeypatch
):
    from app.ai_live.accounting import global_totals
    from app.db.models import AICall
    from app.ai_live.reservation import reserve
    from app.ai_live.models import TrialRequest

    c, _ = learning
    row = begin(c)
    monkeypatch.setattr("app.tutoring.ai.send_response", lambda *_: reply())
    assert action(c, row, "ai_hint").status_code == 200
    with Session(db_engine) as db:
        second = db.scalar(select(Account).where(Account.username == "initial")).owner_id
        first = db.scalar(select(Account).where(Account.username == "learner")).owner_id
        db.add(
            AICall(
                id=uuid4(),
                owner_id=second,
                request_hash="0" * 64,
                model="test-model",
                difficulty="P0",
                state="UNKNOWN",
                reserved_grosz=provider.day_limit_grosz,
                counted_grosz=provider.day_limit_grosz,
                policy_snapshot={},
                created_at=datetime.now(UTC) - timedelta(days=60),
            )
        )
        db.commit()
        assert global_totals(db)[0] > provider.day_limit_grosz
        monkeypatch.setattr("app.ai_live.reservation.read_live_policy", lambda: provider)
        monkeypatch.setattr("app.ai_live.reservation.read_key", lambda: "test-key-never-sent")
        data = TrialRequest(
            request_id=uuid4(), difficulty="P0", policy_hash=provider.digest(), confirm_paid=True
        )
        with pytest.raises(Exception) as error:
            reserve(db, first, data)
        assert error.value.status_code == 429

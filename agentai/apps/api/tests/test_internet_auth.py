from datetime import UTC, datetime, timedelta
from hashlib import sha256
from uuid import uuid4
import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.auth.models import Account, LoginSession
from app.auth.passwords import hash_password, verify_password
from app.db.models import StudentProfile, User

PASSWORD = "initial-test-password-ONLY"
NEW_PASSWORD = "changed-test-password-ONLY"
ORIGIN = "https://tutor.example.test"
COOKIE = "__Host-agentai_session"


@pytest.fixture(scope="module")
def password_hash():
    return hash_password(PASSWORD)


@pytest.fixture
def internet(student_client, db_engine, monkeypatch, password_hash):
    monkeypatch.setattr("app.auth.access.get_engine", lambda: db_engine)
    monkeypatch.setenv("AGENTAI_ACCESS_MODE", "internet")
    monkeypatch.setenv("AGENTAI_PUBLIC_ORIGIN", ORIGIN)
    with Session(db_engine) as session:
        owner = User(display_name="Teacher TEST")
        other = User(display_name="Other TEST")
        session.add_all([owner, other])
        session.flush()
        student = StudentProfile(owner_id=owner.id, pseudonym="Private TEST", exam_year=2027)
        foreign = StudentProfile(owner_id=other.id, pseudonym="Foreign TEST", exam_year=2027)
        session.add_all([student, foreign])
        session.flush()
        session.add_all([
            Account(username="teacher", password_hash=password_hash, role="TEACHER", owner_id=owner.id,
                    active=True, must_change_password=False),
            Account(username="learner", password_hash=password_hash, role="STUDENT", owner_id=owner.id,
                    student_id=student.id, active=True, must_change_password=False),
            Account(username="initial", password_hash=password_hash, role="TEACHER", owner_id=other.id,
                    active=True, must_change_password=True)])
        session.commit()
    student_client.headers["Origin"] = ORIGIN
    yield student_client


def sign_in(client, username="teacher", password=PASSWORD):
    response = client.post("/auth/login", json={"username": username, "password": password})
    if response.status_code == 200:
        # TestClient uses an internal HTTP URL; explicitly forward the Secure cookie as the real web bridge does.
        token = response.cookies[COOKIE]
        client.headers["Cookie"] = f"{COOKIE}={token}"
    return response


def test_local_mode_does_not_enable_login(student_client):
    assert student_client.post("/auth/login", json={"username": "teacher", "password": PASSWORD}).status_code == 404


def test_internet_cannot_fall_back_to_technical_owner(internet):
    assert internet.get("/students").status_code == 401
    assert internet.get("/materials").status_code == 401
    assert internet.post("/generation/preview", json={}).status_code in (401, 422)


def test_login_cookie_and_hashed_storage(internet, db_engine):
    response = sign_in(internet)
    assert response.status_code == 200
    assert response.json() == {"role": "TEACHER", "must_change_password": False}
    cookie = response.headers["set-cookie"].lower()
    for marker in ("secure", "httponly", "samesite=strict", "path=/"):
        assert marker in cookie
    assert "domain=" not in cookie
    token = response.cookies[COOKIE]
    with Session(db_engine) as session:
        row = session.scalar(select(LoginSession))
        assert row.digest == sha256(token.encode()).hexdigest() and row.digest != token
    assert internet.get("/auth/me").status_code == 200
    assert internet.get("/students").json()["total"] == 1
    assert "Foreign" not in internet.get("/students").text


def test_student_cannot_read_teacher_routes(internet):
    assert sign_in(internet, "learner").status_code == 200
    for path in ("/students", "/materials", "/ai/live/status", "/cke/sources"):
        assert internet.get(path).status_code == 403
    assert internet.post("/ai/live/trial", json={}).status_code == 403


def test_cross_origin_and_missing_bridge_rejected(internet):
    assert sign_in(internet).status_code == 200
    assert internet.post("/auth/logout", headers={"Origin": "https://evil.test"}).status_code == 403
    assert internet.get("/auth/me", headers={"X-AgentAI-Internal": ""}).status_code == 403
    assert internet.post("/auth/login", headers={"Origin": "http://tutor.example.test"},
                         json={"username": "teacher", "password": PASSWORD}).status_code == 403


def test_password_change_revokes_every_session(internet):
    first = sign_in(internet, "initial")
    assert first.status_code == 200
    assert internet.get("/students").status_code == 403
    token = first.cookies[COOKIE]
    response = internet.post("/auth/password", json={"current_password": PASSWORD, "new_password": NEW_PASSWORD})
    assert response.status_code == 204
    assert internet.get("/auth/me", headers={"Cookie": f"{COOKIE}={token}"}).status_code == 401
    assert sign_in(internet, "initial", NEW_PASSWORD).status_code == 200
    assert internet.get("/students").status_code == 200


def test_logout_revokes_server_session(internet):
    token = sign_in(internet).cookies[COOKIE]
    assert internet.post("/auth/logout").status_code == 204
    assert internet.get("/auth/me", headers={"Cookie": f"{COOKIE}={token}"}).status_code == 401


def test_expired_and_disabled_sessions(internet, db_engine):
    sign_in(internet)
    with Session(db_engine) as session:
        row = session.scalar(select(LoginSession))
        row.last_seen_at = datetime.now(UTC) - timedelta(minutes=31)
        session.commit()
    assert internet.get("/auth/me").status_code == 401
    sign_in(internet)
    with Session(db_engine) as session:
        account = session.scalar(select(Account).where(Account.username == "teacher"))
        account.active = False
        session.commit()
    assert internet.get("/auth/me").status_code == 401


def test_attempt_limit_survives_http_requests(internet, monkeypatch):
    # Avoid repeated expensive hashing here; test real hashes separately.
    monkeypatch.setattr("app.auth.service.verify_password", lambda *_: False)
    for _ in range(5):
        assert sign_in(internet, "unknown").status_code == 401
    assert sign_in(internet, "unknown").status_code == 429


def test_malformed_public_origin_fails_closed(internet, monkeypatch):
    monkeypatch.setenv("AGENTAI_PUBLIC_ORIGIN", "http://tutor.example.test")
    assert internet.get("/students").status_code == 503


def test_passwords_not_plaintext_and_wrong_password_fails(password_hash):
    assert PASSWORD not in password_hash
    assert verify_password(PASSWORD, password_hash)
    assert not verify_password(NEW_PASSWORD, password_hash)
    assert not verify_password(PASSWORD, "")
    with pytest.raises(ValueError):
        hash_password("short")


def test_profile_owner_is_enforced_by_database(internet, db_engine, password_hash):
    from sqlalchemy.exc import IntegrityError
    with Session(db_engine) as session:
        owners = session.scalars(select(User).where(User.display_name.in_(["Teacher TEST", "Other TEST"]))).all()
        student = session.scalar(select(StudentProfile).where(StudentProfile.owner_id == owners[0].id))
        session.add(Account(id=uuid4(), username="wrong-owner", password_hash=password_hash,
                            role="STUDENT", owner_id=owners[1].id, student_id=student.id,
                            active=True, must_change_password=False))
        with pytest.raises(IntegrityError):
            session.commit()


def test_student_profile_comes_only_from_session(internet):
    sign_in(internet, "learner")
    response = internet.get("/learner/home")
    assert response.status_code == 200
    assert response.json()["pseudonym"] == "Private TEST"
    assert "Foreign" not in response.text and "owner_id" not in response.text
    sign_in(internet, "teacher")
    assert internet.get("/learner/home").status_code == 403

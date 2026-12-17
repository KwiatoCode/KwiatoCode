from datetime import UTC, datetime, timedelta
from hashlib import sha256
import secrets
from sqlalchemy import delete, select
from sqlalchemy.orm import Session
from fastapi import HTTPException
from app.auth.models import Account, LoginGuard, LoginSession
from app.auth.passwords import verify_password
from app.db.models.user import User
from app.db.models.student import StudentProfile


def utc(value: datetime) -> datetime:
    return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)


def guard_login(session: Session, username: str) -> None:
    now = datetime.now(UTC)
    # One seeded row serializes the bounded anonymous-login budget across workers.
    global_guard = session.scalar(select(LoginGuard).where(LoginGuard.key == "global").with_for_update())
    if global_guard is None:
        raise HTTPException(503, "Logowanie nie jest gotowe.")
    if now - utc(global_guard.window_at) >= timedelta(minutes=1):
        global_guard.count, global_guard.window_at = 0, now
    if global_guard.count >= 30:
        raise HTTPException(429, "Zbyt wiele prób. Spróbuj później.", headers={"Retry-After": "60"})
    global_guard.count += 1
    key = sha256(username.encode()).hexdigest()
    guard = session.get(LoginGuard, key)
    if guard is None:
        guard = LoginGuard(key=key, count=0, window_at=now)
        session.add(guard)
    if now - utc(guard.window_at) >= timedelta(minutes=15):
        guard.count, guard.window_at = 0, now
    blocked = guard.count >= 5
    if not blocked:
        guard.count += 1
    # Remove only expired rate-limit counters, not accounts, sessions or cost history.
    session.execute(delete(LoginGuard).where(LoginGuard.key != "global", LoginGuard.window_at < now - timedelta(days=1)).execution_options(synchronize_session="fetch"))
    session.commit()
    if blocked:
        raise HTTPException(429, "Zbyt wiele prób. Spróbuj później.", headers={"Retry-After": "900"})


def account_is_active(session: Session, account: Account) -> bool:
    owner = session.get(User, account.owner_id)
    if not account.active or owner is None or not owner.is_active:
        return False
    if account.role == "STUDENT":
        student = session.get(StudentProfile, account.student_id)
        return student is not None and student.owner_id == account.owner_id
    return account.role == "TEACHER" and account.student_id is None


def login(session: Session, username: str, password: str) -> tuple[Account, str]:
    guard_login(session, username)
    account = session.scalar(select(Account).where(Account.username == username))
    valid = verify_password(password, account.password_hash if account else "")
    if not valid or account is None or not account_is_active(session, account):
        raise HTTPException(401, "Nieprawidłowy login lub hasło.")
    now = datetime.now(UTC)
    token = secrets.token_hex(32)
    session.add(LoginSession(digest=sha256(token.encode()).hexdigest(), account_id=account.id,
                             expires_at=now + timedelta(hours=8), last_seen_at=now))
    session.commit()
    return account, token


def current_account(session: Session, token: str) -> Account:
    import re
    if not re.fullmatch(r"[a-f0-9]{64}", token):
        raise HTTPException(401, "Zaloguj się.")
    row = session.get(LoginSession, sha256(token.encode()).hexdigest())
    now = datetime.now(UTC)
    if row is None or utc(row.expires_at) <= now or utc(row.last_seen_at) + timedelta(minutes=30) <= now:
        raise HTTPException(401, "Sesja wygasła. Zaloguj się ponownie.")
    account = session.get(Account, row.account_id)
    if account is None or not account_is_active(session, account):
        raise HTTPException(401, "Sesja jest nieważna.")
    if now - utc(row.last_seen_at) >= timedelta(minutes=1):
        row.last_seen_at = now
        session.commit()
    return account

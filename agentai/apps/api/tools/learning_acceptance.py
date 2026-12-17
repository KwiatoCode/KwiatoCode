"""Real PostgreSQL race checks, callable only by the isolated acceptance stack."""

import os
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import UUID, uuid4
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.auth.models import Account
from app.db.engine import get_engine
from app.tutoring.models import LearningSession
from app.tutoring.service import start, act


def main():
    if (
        os.environ.get("AGENTAI_ACCEPTANCE") != "1"
        or os.environ.get("AGENTAI_PUBLIC_ORIGIN") != "https://tutor.example.test"
    ):
        raise RuntimeError("Isolated acceptance only")
    engine = get_engine()
    if engine.dialect.name != "postgresql":
        raise RuntimeError("Actual PostgreSQL required")
    barrier = Barrier(2)

    def begin(_):
        with Session(engine) as db:
            account = db.scalar(select(Account).where(Account.username == "learner"))
            barrier.wait(timeout=15)
            return start(db, account, uuid4(), "linear")

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(begin, range(2)))
    assert results[0]["id"] == results[1]["id"]
    row = results[0]
    barrier = Barrier(2)

    def write(_):
        with Session(engine) as db:
            account = db.scalar(select(Account).where(Account.username == "learner"))
            barrier.wait(timeout=15)
            try:
                act(db, account, UUID(row["id"]), uuid4(), row["version"], "hint", "")
                return 200
            except HTTPException as exc:
                db.rollback()
                return exc.status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        outcomes = sorted(pool.map(write, range(2)))
    assert outcomes == [200, 409], outcomes
    with Session(engine) as db:
        saved = db.get(LearningSession, UUID(row["id"]))
        assert saved.version == 2 and len(saved.content["tasks"][0]["hints"]) == 1
        account = db.scalar(select(Account).where(Account.username == "learner"))
        act(db, account, saved.id, uuid4(), saved.version, "stop", "")
    print(
        "POSTGRESQL CONCURRENCY PASS: one active session, serialized version checks, no duplicated hint."
    )


if __name__ == "__main__":
    main()

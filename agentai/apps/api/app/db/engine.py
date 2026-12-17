from collections.abc import Iterator
from functools import lru_cache

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session

from app.db.config import database_url


@lru_cache(maxsize=1)
def get_engine() -> Engine:
    return create_engine(
        database_url(), pool_pre_ping=True, pool_size=3, max_overflow=2,
        pool_timeout=3, hide_parameters=True,
        connect_args={"connect_timeout": 3,
                      "options": "-c statement_timeout=5000 -c lock_timeout=5000"},
    )


def database_session() -> Iterator[Session]:
    # Future endpoints must authorize the owner and explicitly commit writes.
    with Session(get_engine()) as session:
        yield session

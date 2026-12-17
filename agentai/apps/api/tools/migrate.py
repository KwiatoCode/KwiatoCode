from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import text

from app.db.engine import get_engine


def migration_config() -> Config:
    return Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))


def upgrade_database() -> None:
    with get_engine().begin() as connection:
        acquired = connection.execute(text("SELECT pg_try_advisory_xact_lock(19420614)")).scalar_one()
        if not acquired:
            raise RuntimeError("Inna migracja jest w toku. Ponow uruchomienie po jej zakonczeniu.")
        config = migration_config()
        config.attributes["connection"] = connection
        command.upgrade(config, "head")
    print("MIGRACJE OK: baza jest w aktualnej wersji.", flush=True)


if __name__ == "__main__":
    upgrade_database()

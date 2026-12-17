"""Read-only schema checks and rolled-back writes in the real database."""
import json
from urllib.request import urlopen

from alembic import command

from app.db.engine import get_engine
from app.db.readiness import check_database
from tools.db_roundtrip import verify_roundtrip
from tools.migrate import migration_config, upgrade_database


def main() -> None:
    engine = get_engine()
    check_database(engine)
    print("SCHEMA OK: tabele domenowe i rejestr AI i aktualna wersja Alembic")
    upgrade_database()
    upgrade_database()
    with engine.connect() as connection:
        config = migration_config()
        config.attributes["connection"] = connection
        command.check(config)
    print("MIGRACJE OK: ponowienie i zgodnosc modeli ze schematem")
    verify_roundtrip(engine)
    with urlopen("http://127.0.0.1:8000/ready", timeout=10) as response:
        if response.status != 200 or json.load(response) != {"status": "ok", "database": "ok", "schema": "ok"}:
            raise RuntimeError("Readiness HTTP failed")
    print("HTTP READY OK: API -> SQLAlchemy -> PostgreSQL")


if __name__ == "__main__":
    main()

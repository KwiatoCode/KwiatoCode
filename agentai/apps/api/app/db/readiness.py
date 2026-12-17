from sqlalchemy import Engine, select, text

from app.db.base import HEAD_REVISION
from app.db.models import PlanSessionEvent, StudyPlan, Assessment, AICall, GeneratedArtifact, StudentProfile, User


class SchemaNotReady(RuntimeError):
    pass


def check_database(engine: Engine) -> None:
    with engine.connect() as connection:
        if connection.execute(text("SELECT 1")).scalar_one() != 1:
            raise SchemaNotReady("Baza nie odpowiada poprawnie.")
        revisions = set(connection.execute(text("SELECT version_num FROM alembic_version")).scalars())
        if revisions != {HEAD_REVISION}:
            raise SchemaNotReady("Wymagane migracje bazy.")
        # LIMIT 0 checks all mapped columns without reading any student data.
        for model in (User, StudentProfile, GeneratedArtifact, AICall, Assessment, StudyPlan, PlanSessionEvent):
            connection.execute(select(model).limit(0))

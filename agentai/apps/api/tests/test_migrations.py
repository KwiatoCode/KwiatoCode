import io

from alembic import command
from alembic.script import ScriptDirectory
from sqlalchemy import Engine

from app.db.base import HEAD_REVISION
from tools.migrate import migration_config


def test_immutable_chain_has_one_head() -> None:
    assert ScriptDirectory.from_config(migration_config()).get_heads() == [HEAD_REVISION]


def test_postgresql_offline_sql() -> None:
    config = migration_config()
    output = io.StringIO()
    config.output_buffer = output
    command.upgrade(config, "head", sql=True)
    sql = output.getvalue()
    for name in ["users", "student_profiles", "generated_artifacts", "alembic_version"]:
        assert f"CREATE TABLE {name}" in sql
    assert "JSONB" in sql and "fk_artifact_student_owner" in sql
    assert "DROP TABLE" not in sql


def test_repeat_upgrade_and_metadata_match(db_engine: Engine) -> None:
    with db_engine.begin() as connection:
        config = migration_config()
        config.attributes["connection"] = connection
        command.upgrade(config, "head")
        command.upgrade(config, "head")
        command.check(config)

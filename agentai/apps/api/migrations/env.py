from alembic import context

from app.db.base import Base
from app.db.engine import get_engine
from app.db.models import GeneratedArtifact, StudentProfile, User  # noqa: F401


def run(connection):
    context.configure(connection=connection, target_metadata=Base.metadata,
                      compare_type=True, compare_server_default=True)
    with context.begin_transaction():
        context.run_migrations()


if context.is_offline_mode():
    context.configure(dialect_name="postgresql", target_metadata=Base.metadata,
                      literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()
else:
    supplied = context.config.attributes.get("connection")
    if supplied is not None:
        run(supplied)
    else:
        with get_engine().connect() as connection:
            run(connection)

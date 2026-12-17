"""Wlasciciel danych. Nie jest to jeszcze modul logowania."""
from alembic import op
import sqlalchemy as sa

revision = "stage4_001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("display_name", sa.String(80), nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.CheckConstraint("length(trim(display_name)) BETWEEN 1 AND 80", name="ck_user_name"),
    )


def downgrade() -> None:
    # Manual downgrade is destructive; the installer never calls it.
    op.drop_table("users")

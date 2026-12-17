"""Pseudonimowe profile; bez danych rzeczywistych i bez endpointow CRUD."""
from alembic import op
import sqlalchemy as sa

revision = "stage4_002"
down_revision = "stage4_001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "student_profiles",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("owner_id", sa.Uuid(), nullable=False),
        sa.Column("pseudonym", sa.String(80), nullable=False),
        sa.Column("exam_year", sa.SmallInteger(), nullable=False),
        sa.Column("target_percent", sa.SmallInteger(), server_default="60", nullable=False),
        sa.Column("lessons_per_week", sa.SmallInteger(), server_default="1", nullable=False),
        sa.Column("study_minutes_per_week", sa.SmallInteger(), server_default="120", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["owner_id"], ["users.id"], name="fk_student_owner", ondelete="RESTRICT"),
        sa.UniqueConstraint("id", "owner_id", name="uq_student_owner"),
        sa.CheckConstraint("length(trim(pseudonym)) BETWEEN 1 AND 80", name="ck_student_name"),
        sa.CheckConstraint("exam_year BETWEEN 2000 AND 2200", name="ck_student_year"),
        sa.CheckConstraint("target_percent BETWEEN 0 AND 100", name="ck_student_target"),
        sa.CheckConstraint("lessons_per_week BETWEEN 0 AND 14", name="ck_student_lessons"),
        sa.CheckConstraint("study_minutes_per_week BETWEEN 0 AND 10080", name="ck_student_time"),
    )
    op.create_index("ix_student_profiles_owner_id", "student_profiles", ["owner_id"])


def downgrade() -> None:
    op.drop_table("student_profiles")

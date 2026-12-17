"""Add learning data only; no live account, policy or cost-history rewriting."""

from alembic import op
import sqlalchemy as sa

revision = "learning_001"
down_revision = "internet_001"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "teaching_grants",
        sa.Column("student_id", sa.Uuid(), primary_key=True),
        sa.Column(
            "owner_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
        ),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("catalog_hash", sa.String(64), nullable=False),
        sa.Column("skills", sa.JSON(), nullable=False),
        sa.Column("session_limit_grosz", sa.Integer(), nullable=False),
        sa.Column("month_limit_grosz", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["student_id", "owner_id"],
            ["student_profiles.id", "student_profiles.owner_id"],
            ondelete="RESTRICT",
        ),
        sa.CheckConstraint(
            "version >= 1 AND session_limit_grosz >= 0 AND month_limit_grosz >= session_limit_grosz",
            name="ck_teaching_limits",
        ),
    )
    op.create_index("ix_teaching_grants_owner_id", "teaching_grants", ["owner_id"])
    op.create_table(
        "learning_sessions",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column("student_id", sa.Uuid(), nullable=False),
        sa.Column(
            "owner_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
        ),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("catalog_hash", sa.String(64), nullable=False),
        sa.Column("content", sa.JSON(), nullable=False),
        sa.ForeignKeyConstraint(
            ["student_id", "owner_id"],
            ["student_profiles.id", "student_profiles.owner_id"],
            ondelete="RESTRICT",
        ),
        sa.CheckConstraint(
            "status IN ('ACTIVE','COMPLETE','STOPPED','EXPIRED')", name="ck_learning_status"
        ),
    )
    for column in ("student_id", "owner_id"):
        op.create_index(f"ix_learning_sessions_{column}", "learning_sessions", [column])
    op.create_index(
        "uq_learning_active_student",
        "learning_sessions",
        ["student_id"],
        unique=True,
        postgresql_where=sa.text("status = 'ACTIVE'"),
        sqlite_where=sa.text("status = 'ACTIVE'"),
    )
    op.create_table(
        "tutor_calls",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "owner_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
        ),
        sa.Column(
            "student_id",
            sa.Uuid(),
            sa.ForeignKey("student_profiles.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "session_id",
            sa.Uuid(),
            sa.ForeignKey("learning_sessions.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("request_hash", sa.String(64), nullable=False),
        sa.Column("state", sa.String(16), nullable=False),
        sa.Column("reserved_grosz", sa.Integer(), nullable=False),
        sa.Column("counted_grosz", sa.Integer(), nullable=False),
        sa.Column("content", sa.JSON(), nullable=False),
        sa.CheckConstraint("reserved_grosz >= 0 AND counted_grosz >= 0", name="ck_tutor_cost"),
        sa.CheckConstraint(
            "state IN ('PENDING','COMPLETE','FAILED','UNKNOWN','OVERRUN')", name="ck_tutor_state"
        ),
    )
    for column in ("student_id", "owner_id", "session_id"):
        op.create_index(f"ix_tutor_calls_{column}", "tutor_calls", [column])


def downgrade():
    raise RuntimeError("Learning history cannot be deleted by an automatic downgrade.")

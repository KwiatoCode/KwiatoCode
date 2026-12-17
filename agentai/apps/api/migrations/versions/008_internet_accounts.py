"""Internet accounts; no rewrite or reassignment of existing student data."""
from datetime import UTC, datetime
from alembic import op
import sqlalchemy as sa

revision = "internet_001"
down_revision = "stage14b_001"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("auth_accounts",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("username", sa.String(64), nullable=False, unique=True),
        sa.Column("password_hash", sa.String(256), nullable=False),
        sa.Column("role", sa.String(16), nullable=False),
        sa.Column("owner_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("student_id", sa.Uuid(), unique=True, nullable=True),
        sa.Column("active", sa.Boolean(), nullable=False),
        sa.Column("must_change_password", sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(["student_id", "owner_id"], ["student_profiles.id", "student_profiles.owner_id"], name="fk_auth_student_owner", ondelete="RESTRICT"),
        sa.CheckConstraint("role IN ('TEACHER','STUDENT')", name="ck_auth_role"),
        sa.CheckConstraint("(role = 'TEACHER' AND student_id IS NULL) OR (role = 'STUDENT' AND student_id IS NOT NULL)", name="ck_auth_student_role"))
    op.create_table("auth_sessions",
        sa.Column("digest", sa.String(64), primary_key=True),
        sa.Column("account_id", sa.Uuid(), sa.ForeignKey("auth_accounts.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=False))
    op.create_index("ix_auth_sessions_account_id", "auth_sessions", ["account_id"])
    guards = op.create_table("auth_login_guards",
        sa.Column("key", sa.String(64), primary_key=True),
        sa.Column("count", sa.Integer(), nullable=False),
        sa.Column("window_at", sa.DateTime(timezone=True), nullable=False))
    op.bulk_insert(guards, [{"key": "global", "count": 0, "window_at": datetime.now(UTC)}])


def downgrade():
    raise RuntimeError("Kont i sesji nie usuwamy automatycznie. Wymagana osobna procedura.")

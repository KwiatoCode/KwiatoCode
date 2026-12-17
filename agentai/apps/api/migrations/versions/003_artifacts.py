"""Miejsce na przyszle materialy; bez generatora i publikacji."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision = "stage4_003"
down_revision = "stage4_002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "generated_artifacts",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("owner_id", sa.Uuid(), nullable=False),
        sa.Column("student_id", sa.Uuid(), nullable=True),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("status", sa.String(20), server_default="DRAFT", nullable=False),
        sa.Column("content", sa.JSON().with_variant(JSONB(), "postgresql"), server_default="{}", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["owner_id"], ["users.id"], name="fk_artifact_owner", ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["student_id", "owner_id"], ["student_profiles.id", "student_profiles.owner_id"],
                                name="fk_artifact_student_owner", ondelete="RESTRICT"),
        sa.CheckConstraint("length(trim(title)) BETWEEN 1 AND 200", name="ck_artifact_title"),
        sa.CheckConstraint("status IN ('DRAFT', 'REQUIRES_REVIEW', 'READY', 'FAILED')", name="ck_artifact_status"),
    )
    op.create_index("ix_generated_artifacts_owner_id", "generated_artifacts", ["owner_id"])
    op.create_index("ix_generated_artifacts_student_id", "generated_artifacts", ["student_id"])


def downgrade() -> None:
    op.drop_table("generated_artifacts")

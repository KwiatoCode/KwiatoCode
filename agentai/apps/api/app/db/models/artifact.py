from uuid import UUID

from sqlalchemy import JSON, CheckConstraint, ForeignKey, ForeignKeyConstraint, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, Record


class GeneratedArtifact(Record, Base):
    __tablename__ = "generated_artifacts"
    __table_args__ = (
        ForeignKeyConstraint(
            ["student_id", "owner_id"], ["student_profiles.id", "student_profiles.owner_id"],
            name="fk_artifact_student_owner", ondelete="RESTRICT",
        ),
        CheckConstraint("length(trim(title)) BETWEEN 1 AND 200", name="ck_artifact_title"),
        CheckConstraint("status IN ('DRAFT', 'REQUIRES_REVIEW', 'READY', 'FAILED')",
                        name="ck_artifact_status"),
    )
    owner_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", name="fk_artifact_owner", ondelete="RESTRICT"), index=True,
    )
    student_id: Mapped[UUID | None] = mapped_column(index=True)
    title: Mapped[str] = mapped_column(String(200))
    status: Mapped[str] = mapped_column(String(20), server_default="DRAFT")
    content: Mapped[dict[str, object]] = mapped_column(
        JSON().with_variant(JSONB(), "postgresql"), default=dict, server_default="{}",
    )

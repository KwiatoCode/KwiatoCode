from typing import Any
from uuid import UUID
from sqlalchemy import (
    JSON,
    CheckConstraint,
    ForeignKey,
    ForeignKeyConstraint,
    Integer,
    String,
    Index,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base, Record


class TeachingGrant(Base):
    __tablename__ = "teaching_grants"
    __table_args__ = (
        ForeignKeyConstraint(
            ["student_id", "owner_id"],
            ["student_profiles.id", "student_profiles.owner_id"],
            ondelete="RESTRICT",
        ),
        CheckConstraint(
            "version >= 1 AND session_limit_grosz >= 0 AND month_limit_grosz >= session_limit_grosz",
            name="ck_teaching_limits",
        ),
    )
    student_id: Mapped[UUID] = mapped_column(primary_key=True)
    owner_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True)
    version: Mapped[int] = mapped_column(Integer)
    catalog_hash: Mapped[str] = mapped_column(String(64))
    skills: Mapped[list[str]] = mapped_column(JSON)
    session_limit_grosz: Mapped[int] = mapped_column(Integer, default=0)
    month_limit_grosz: Mapped[int] = mapped_column(Integer, default=0)


class LearningSession(Record, Base):
    __tablename__ = "learning_sessions"
    __table_args__ = (
        ForeignKeyConstraint(
            ["student_id", "owner_id"],
            ["student_profiles.id", "student_profiles.owner_id"],
            ondelete="RESTRICT",
        ),
        CheckConstraint(
            "status IN ('ACTIVE','COMPLETE','STOPPED','EXPIRED')", name="ck_learning_status"
        ),
        Index(
            "uq_learning_active_student",
            "student_id",
            unique=True,
            postgresql_where=text("status = 'ACTIVE'"),
            sqlite_where=text("status = 'ACTIVE'"),
        ),
    )
    student_id: Mapped[UUID] = mapped_column(index=True)
    owner_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True)
    status: Mapped[str] = mapped_column(String(16))
    version: Mapped[int] = mapped_column(Integer)
    catalog_hash: Mapped[str] = mapped_column(String(64))
    content: Mapped[dict[str, Any]] = mapped_column(JSON)


class TutorCall(Record, Base):
    __tablename__ = "tutor_calls"
    __table_args__ = (
        CheckConstraint("reserved_grosz >= 0 AND counted_grosz >= 0", name="ck_tutor_cost"),
        CheckConstraint(
            "state IN ('PENDING','COMPLETE','FAILED','UNKNOWN','OVERRUN')", name="ck_tutor_state"
        ),
    )
    owner_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True)
    student_id: Mapped[UUID] = mapped_column(
        ForeignKey("student_profiles.id", ondelete="RESTRICT"), index=True
    )
    session_id: Mapped[UUID] = mapped_column(
        ForeignKey("learning_sessions.id", ondelete="RESTRICT"), index=True
    )
    request_hash: Mapped[str] = mapped_column(String(64))
    state: Mapped[str] = mapped_column(String(16))
    reserved_grosz: Mapped[int] = mapped_column(Integer)
    counted_grosz: Mapped[int] = mapped_column(Integer)
    content: Mapped[dict[str, Any]] = mapped_column(JSON)

from uuid import UUID

from sqlalchemy import CheckConstraint, ForeignKey, SmallInteger, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, Record


class StudentProfile(Record, Base):
    __tablename__ = "student_profiles"
    __table_args__ = (
        UniqueConstraint("id", "owner_id", name="uq_student_owner"),
        CheckConstraint("length(trim(pseudonym)) BETWEEN 1 AND 80", name="ck_student_name"),
        CheckConstraint("exam_year BETWEEN 2000 AND 2200", name="ck_student_year"),
        CheckConstraint("target_percent BETWEEN 0 AND 100", name="ck_student_target"),
        CheckConstraint("lessons_per_week BETWEEN 0 AND 14", name="ck_student_lessons"),
        CheckConstraint("study_minutes_per_week BETWEEN 0 AND 10080", name="ck_student_time"),
    )
    owner_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", name="fk_student_owner", ondelete="RESTRICT"), index=True,
    )
    pseudonym: Mapped[str] = mapped_column(String(80))
    exam_year: Mapped[int] = mapped_column(SmallInteger)
    target_percent: Mapped[int] = mapped_column(SmallInteger, server_default="60")
    lessons_per_week: Mapped[int] = mapped_column(SmallInteger, server_default="1")
    study_minutes_per_week: Mapped[int] = mapped_column(SmallInteger, server_default="120")

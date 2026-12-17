from uuid import UUID
from sqlalchemy import JSON, ForeignKey, ForeignKeyConstraint, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base, Record

class StudyPlan(Record, Base):
    __tablename__ = 'study_plans'
    __table_args__ = (ForeignKeyConstraint(['student_id', 'owner_id'], ['student_profiles.id', 'student_profiles.owner_id'], name='fk_plan_student_owner', ondelete='RESTRICT'),)
    owner_id: Mapped[UUID] = mapped_column(ForeignKey('users.id', name='fk_plan_owner', ondelete='RESTRICT'), index=True)
    student_id: Mapped[UUID] = mapped_column(index=True)
    request_hash: Mapped[str] = mapped_column(String(64))
    content_hash: Mapped[str] = mapped_column(String(64))
    content: Mapped[dict[str, object]] = mapped_column(JSON().with_variant(JSONB(), 'postgresql'))

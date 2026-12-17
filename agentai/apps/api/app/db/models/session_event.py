from uuid import UUID
from sqlalchemy import CheckConstraint, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base, Record

class PlanSessionEvent(Record, Base):
    # Ownership is inherited from study_plans; never supplied by the client.
    __tablename__ = 'plan_session_events'
    __table_args__ = (
        UniqueConstraint('plan_id', 'revision', name='uq_plan_event_revision'),
        CheckConstraint('session_number BETWEEN 1 AND 12', name='ck_plan_event_number'),
        CheckConstraint('revision BETWEEN 1 AND 2147483647', name='ck_plan_event_revision'),
        CheckConstraint("status IN ('PLANNED','DONE','SKIPPED')", name='ck_plan_event_status'),
    )
    plan_id: Mapped[UUID] = mapped_column(ForeignKey('study_plans.id', name='fk_session_event_plan', ondelete='RESTRICT'), index=True)
    session_number: Mapped[int] = mapped_column(Integer)
    revision: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(16))
    request_hash: Mapped[str] = mapped_column(String(64))

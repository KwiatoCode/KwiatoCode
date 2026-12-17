from datetime import datetime
from uuid import UUID
from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, JSON, String
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base, Record

class AICall(Record, Base):
    __tablename__ = 'ai_calls'
    __table_args__ = (CheckConstraint('reserved_grosz >= 0 AND counted_grosz >= 0', name='ck_ai_cost'), CheckConstraint("state IN ('PENDING','COMPLETE','FAILED','UNKNOWN','OVERRUN')", name='ck_ai_state'))
    owner_id: Mapped[UUID] = mapped_column(ForeignKey('users.id', ondelete='RESTRICT'), index=True)
    request_hash: Mapped[str] = mapped_column(String(64))
    model: Mapped[str] = mapped_column(String(100))
    difficulty: Mapped[str] = mapped_column(String(2))
    state: Mapped[str] = mapped_column(String(16))
    reserved_grosz: Mapped[int] = mapped_column(Integer)
    counted_grosz: Mapped[int] = mapped_column(Integer)
    input_tokens: Mapped[int | None] = mapped_column(Integer)
    output_tokens: Mapped[int | None] = mapped_column(Integer)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    error_code: Mapped[str | None] = mapped_column(String(40))
    result: Mapped[dict[str, object] | None] = mapped_column(JSON)
    policy_snapshot: Mapped[dict[str, object]] = mapped_column(JSON)

"""Internet identities are separate from the historical technical local owner."""
from datetime import datetime
from uuid import UUID
from sqlalchemy import CheckConstraint, DateTime, ForeignKey, ForeignKeyConstraint, String
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base, Record


class Account(Record, Base):
    __tablename__ = "auth_accounts"
    __table_args__ = (
        CheckConstraint("role IN ('TEACHER','STUDENT')", name="ck_auth_role"),
        CheckConstraint("(role = 'TEACHER' AND student_id IS NULL) OR (role = 'STUDENT' AND student_id IS NOT NULL)", name="ck_auth_student_role"),
        ForeignKeyConstraint(["student_id", "owner_id"], ["student_profiles.id", "student_profiles.owner_id"], name="fk_auth_student_owner", ondelete="RESTRICT"),
    )
    username: Mapped[str] = mapped_column(String(64), unique=True)
    password_hash: Mapped[str] = mapped_column(String(256))
    role: Mapped[str] = mapped_column(String(16))
    owner_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    student_id: Mapped[UUID | None] = mapped_column(nullable=True, unique=True)
    active: Mapped[bool] = mapped_column(default=True)
    must_change_password: Mapped[bool] = mapped_column(default=True)


class LoginSession(Base):
    __tablename__ = "auth_sessions"
    digest: Mapped[str] = mapped_column(String(64), primary_key=True)
    account_id: Mapped[UUID] = mapped_column(ForeignKey("auth_accounts.id", ondelete="RESTRICT"), index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class LoginGuard(Base):
    __tablename__ = "auth_login_guards"
    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    count: Mapped[int] = mapped_column(default=0)
    window_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

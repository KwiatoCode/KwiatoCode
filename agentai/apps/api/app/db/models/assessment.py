from uuid import UUID
from sqlalchemy import JSON, ForeignKey, ForeignKeyConstraint, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base, Record

class Assessment(Record, Base):
    __tablename__ = 'assessments'
    __table_args__ = (ForeignKeyConstraint(['student_id', 'owner_id'], ['student_profiles.id', 'student_profiles.owner_id'], name='fk_assessment_student_owner', ondelete='RESTRICT'),)
    owner_id: Mapped[UUID] = mapped_column(ForeignKey('users.id', name='fk_assessment_owner', ondelete='RESTRICT'), index=True)
    student_id: Mapped[UUID] = mapped_column(index=True)
    material_id: Mapped[UUID] = mapped_column(ForeignKey('generated_artifacts.id', name='fk_assessment_material', ondelete='RESTRICT'), index=True)
    request_hash: Mapped[str] = mapped_column(String(64))
    content: Mapped[dict[str, object]] = mapped_column(JSON().with_variant(JSONB(), 'postgresql'))

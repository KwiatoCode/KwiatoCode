"""Immutable local study proposals, no changes to existing data."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB
revision = 'stage14a_001'
down_revision = 'stage13a_001'
branch_labels = None
depends_on = None

def upgrade() -> None:
    op.create_table('study_plans',
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('owner_id', sa.Uuid(), nullable=False),
        sa.Column('student_id', sa.Uuid(), nullable=False),
        sa.Column('request_hash', sa.String(64), nullable=False),
        sa.Column('content_hash', sa.String(64), nullable=False),
        sa.Column('content', sa.JSON().with_variant(JSONB(), 'postgresql'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['owner_id'], ['users.id'], name='fk_plan_owner', ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['student_id', 'owner_id'], ['student_profiles.id', 'student_profiles.owner_id'], name='fk_plan_student_owner', ondelete='RESTRICT'))
    for column in ('owner_id', 'student_id'):
        op.create_index(f'ix_study_plans_{column}', 'study_plans', [column])

def downgrade() -> None:
    raise RuntimeError('Wycofanie planów wymaga osobnej decyzji. Nie usuwaj danych automatycznie.')

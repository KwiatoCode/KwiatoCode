"""Append-only tutor observations; existing proposals stay unchanged."""
from alembic import op
import sqlalchemy as sa
revision = 'stage14b_001'
down_revision = 'stage14a_001'
branch_labels = None
depends_on = None

def upgrade() -> None:
    op.create_table('plan_session_events',
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('plan_id', sa.Uuid(), nullable=False),
        sa.Column('session_number', sa.Integer(), nullable=False),
        sa.Column('revision', sa.Integer(), nullable=False),
        sa.Column('status', sa.String(16), nullable=False),
        sa.Column('request_hash', sa.String(64), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['plan_id'], ['study_plans.id'], name='fk_session_event_plan', ondelete='RESTRICT'),
        sa.UniqueConstraint('plan_id', 'revision', name='uq_plan_event_revision'),
        sa.CheckConstraint('session_number BETWEEN 1 AND 12', name='ck_plan_event_number'),
        sa.CheckConstraint('revision BETWEEN 1 AND 2147483647', name='ck_plan_event_revision'),
        sa.CheckConstraint("status IN ('PLANNED','DONE','SKIPPED')", name='ck_plan_event_status'))
    op.create_index('ix_plan_session_events_plan_id', 'plan_session_events', ['plan_id'])

def downgrade() -> None:
    raise RuntimeError('Wycofanie realizacji sesji wymaga osobnej decyzji; nie usuwaj danych automatycznie.')

"""Metered AI trials; no alteration of existing material records."""
from alembic import op
import sqlalchemy as sa
revision = 'stage12b_001'
down_revision = 'stage4_003'
branch_labels = None
depends_on = None

def upgrade() -> None:
    op.create_table('ai_calls', sa.Column('id', sa.Uuid(), nullable=False), sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False), sa.Column('owner_id', sa.Uuid(), nullable=False), sa.Column('request_hash', sa.String(64), nullable=False), sa.Column('model', sa.String(100), nullable=False), sa.Column('difficulty', sa.String(2), nullable=False), sa.Column('state', sa.String(16), nullable=False), sa.Column('reserved_grosz', sa.Integer(), nullable=False), sa.Column('counted_grosz', sa.Integer(), nullable=False), sa.Column('input_tokens', sa.Integer()), sa.Column('output_tokens', sa.Integer()), sa.Column('finished_at', sa.DateTime(timezone=True)), sa.Column('error_code', sa.String(40)), sa.Column('result', sa.JSON()), sa.Column('policy_snapshot', sa.JSON(), nullable=False), sa.PrimaryKeyConstraint('id'), sa.ForeignKeyConstraint(['owner_id'], ['users.id'], ondelete='RESTRICT'), sa.CheckConstraint('reserved_grosz >= 0 AND counted_grosz >= 0', name='ck_ai_cost'), sa.CheckConstraint("state IN ('PENDING','COMPLETE','FAILED','UNKNOWN','OVERRUN')", name='ck_ai_state'))
    op.create_index('ix_ai_calls_owner_id', 'ai_calls', ['owner_id'])

def downgrade() -> None:
    raise RuntimeError('Nie usuwaj rejestru kosztów automatycznie. Wymagany ręczny plan wycofania.')

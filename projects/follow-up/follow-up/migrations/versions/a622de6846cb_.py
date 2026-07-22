"""empty message

Revision ID: a622de6846cb
Revises: b34e2ba0a42c
Create Date: 2026-04-15 10:38:31.651665

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = 'a622de6846cb'
down_revision = 'b34e2ba0a42c'
branch_labels = None
depends_on = None


def upgrade():
    op.execute(""" ALTER TABLE plan.initiatives_oaes DROP COLUMN IF EXISTS completed_implement; """)

    op.create_table(
        'initiatives_completed_implement',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('initiative_oae_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('anio', sa.Integer(), nullable=True),
        sa.Column('completed_implement', sa.Boolean(), server_default=sa.text('false'), nullable=True),
        sa.Column('active', sa.Boolean(), nullable=True, server_default=sa.text('true')),
        sa.Column('created_at', sa.TIMESTAMP(), nullable=False),
        sa.Column('update_at', sa.TIMESTAMP(), nullable=False),
        sa.Column('deleted_at', sa.TIMESTAMP(timezone=True), nullable=True),
        
        sa.ForeignKeyConstraint(['initiative_oae_id'], ['plan.initiatives_oaes.id'], name='initiatives_completed_implement_initiative_oae_id_fkey'),
        sa.PrimaryKeyConstraint('id', name='initiatives_completed_implement_pkey'),
        sa.UniqueConstraint('initiative_oae_id', 'anio', name='initiatives_completed_implement_unique'),
        schema='plan'
    )

def downgrade():
    op.drop_table('initiatives_completed_implement', schema='plan')
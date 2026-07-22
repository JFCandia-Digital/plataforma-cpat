"""empty message

Revision ID: 5fd6fa14058e
Revises: 6a37d34df0c4
Create Date: 2025-08-01 15:06:05.345327

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '5fd6fa14058e'
down_revision = '6a37d34df0c4'
branch_labels = None
depends_on = None

def upgrade():

    op.create_table(
        'instruments_oaes_statistics',
        sa.Column('id', sa.UUID(as_uuid=True), nullable=False),
        sa.Column('instrument_id', sa.UUID(as_uuid=True), nullable=False),
        sa.Column('oae_id', sa.UUID(as_uuid=True), nullable=False),
        sa.Column('statistic', sa.dialects.postgresql.JSONB, nullable=True),
        sa.Column('active', sa.Boolean(), nullable=True, server_default=sa.text('true')),
        sa.Column('created_at', sa.TIMESTAMP(), nullable=False),
        sa.Column('update_at', sa.TIMESTAMP(), nullable=False),
        sa.Column('deleted_at', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint('id', name='instruments_oaes_statistics_pkey'),
        sa.UniqueConstraint('instrument_id', 'oae_id', name='instruments_oaes_statistics_unique'),
        sa.ForeignKeyConstraint(['oae_id'], ['public.oae.id'], name='instruments_oaes_statistics_oae_id_fkey'),
        sa.ForeignKeyConstraint(['instrument_id'], ['plan.instruments.id'], name='instruments_oaes_statistics_instrument_id_fkey'),
        schema='plan'
    )


def downgrade():
    op.drop_table('instruments_oaes_statistics', schema='plan')

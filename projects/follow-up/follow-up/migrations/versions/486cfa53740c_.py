"""empty message

Revision ID: 486cfa53740c
Revises: 7cb4f081bcc0
Create Date: 2025-09-15 12:44:33.330472

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision = '486cfa53740c'
down_revision = '7cb4f081bcc0'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'period_plan',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('oae_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('period_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('period_oae_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('period_oae_state_id', sa.Integer(), nullable=False, server_default="1"),
        sa.Column('sent_at', sa.TIMESTAMP(), nullable=True),
        sa.Column('active', sa.Boolean(), nullable=True),
        sa.Column('created_at', sa.TIMESTAMP(), nullable=False),
        sa.Column('update_at', sa.TIMESTAMP(), nullable=False),
        sa.Column('deleted_at', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint('id', name='period_plan_pkey'),
        sa.UniqueConstraint('oae_id', 'period_id', 'period_oae_state_id', name='period_plan_unq'),
        sa.ForeignKeyConstraint(['oae_id'], ['oae.id'], name='oae_id_fkey'),
        sa.ForeignKeyConstraint(['period_id'], ['period.id'], name='period_plan_id_fkey'),
        sa.ForeignKeyConstraint(['period_oae_id'], ['period_oae.id'], name='period_oae_id_fkey'),
        sa.ForeignKeyConstraint(['period_oae_state_id'], ['period_oae_state.id'], name='period_plan_oae_state_id_fkey')
    )


def downgrade():
    op.drop_table('period_plan')

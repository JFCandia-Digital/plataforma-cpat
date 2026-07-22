"""

Revision ID: ab9731f538d2
Revises: e38d3e3e3454
Create Date: 2025-03-20 11:13:05.985596

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy import text
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision = 'ab9731f538d2'
down_revision = 'e38d3e3e3454'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('period_oae',
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('oae_id', sa.UUID(), nullable=False),
    sa.Column('period_id', sa.UUID(), nullable=False),
    #sa.Column('period_oae_state_id', sa.Integer(), nullable=False, default=1), #default=1 se utiliza para valores por defecto a nivel de Python
    sa.Column('period_oae_state_id', sa.Integer(), nullable=False, server_default=text('1')), #Esto asegura que el valor predeterminado sea 1 a nivel de la base de datos
    sa.Column('sent_at', postgresql.TIMESTAMP(), nullable=True),
    sa.Column('active', sa.BOOLEAN(), nullable=True),
    sa.Column('created_at', postgresql.TIMESTAMP(), nullable=False),
    sa.Column('update_at', postgresql.TIMESTAMP(), nullable=False),
    sa.Column('deleted_at', postgresql.TIMESTAMP(timezone=True), nullable=True),
    sa.PrimaryKeyConstraint('id', name='period_oae_pkey'),
    sa.ForeignKeyConstraint(['period_id'], ['period.id'], name='period_id_fkey'),
    sa.ForeignKeyConstraint(['period_oae_state_id'], ['period_oae_state.id'], name='period_oae_state_id_fkey'),
    sa.UniqueConstraint('oae_id', 'period_id', 'period_oae_state_id', name='period_oae_unq')
    )

def downgrade():
    op.drop_table('period_oae')

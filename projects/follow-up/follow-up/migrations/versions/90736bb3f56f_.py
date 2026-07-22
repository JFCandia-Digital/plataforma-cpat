"""empty message

Revision ID: 90736bb3f56f
Revises: 8966ac1396f0
Create Date: 2026-01-23 16:04:24.499530

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '90736bb3f56f'
down_revision = '8966ac1396f0'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'oae_dipres_code',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('oae_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('codigo_dipres', sa.String(), nullable=False),
        sa.Column('anio', sa.Integer(), nullable=False),
        sa.Column('active', sa.Boolean(), server_default=sa.text('true'), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('update_at', sa.DateTime(), nullable=False),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['oae_id'], ['public.oae.id'], name='oae_dipres_code_oae_id_fkey'),
        schema='public'
    )

def downgrade():
    op.drop_table('oae_dipres_code', schema='public')
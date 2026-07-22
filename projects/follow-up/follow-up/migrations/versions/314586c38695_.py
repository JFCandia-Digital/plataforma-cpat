"""empty message

Revision ID: 314586c38695
Revises: 0ced771315f9
Create Date: 2026-04-06 09:48:29.073933

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '314586c38695'
down_revision = '0ced771315f9'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'oae_implementation_progress',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('oae_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('progress', sa.Text(), nullable=True),
        sa.Column('difficulties', sa.Text(), nullable=True),
        sa.Column('aspects', sa.Text(), nullable=True),
        sa.Column('observations', sa.Text(), nullable=True),
        sa.Column('percentage', sa.Integer(), nullable=True),
        sa.Column('active', sa.Boolean(), nullable=True, server_default=sa.text('true')),
        sa.Column('created_at', sa.TIMESTAMP(), nullable=False),
        sa.Column('update_at', sa.TIMESTAMP(), nullable=False),
        sa.Column('deleted_at', sa.TIMESTAMP(timezone=True), nullable=True),
        
        sa.PrimaryKeyConstraint('id', name='oae_implementation_progress_pkey'),
        
        sa.ForeignKeyConstraint(
            ['oae_id'], ['public.oae.id'], 
            name='oae_id_fkey'
        ),
        schema='plan'
    )

def downgrade():
    op.drop_table('oae_implementation_progress', schema='plan')
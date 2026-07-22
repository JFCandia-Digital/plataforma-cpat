"""empty message

Revision ID: 522ff25ed6f8
Revises: 02093ca7e2ab
Create Date: 2025-09-17 11:19:43.362534

"""
from alembic import op
import sqlalchemy as sa
import uuid

# revision identifiers, used by Alembic.
revision = '522ff25ed6f8'
down_revision = '02093ca7e2ab'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'oae_objetives',
        sa.Column('id', sa.UUID(as_uuid=True), primary_key=True, nullable=False, default=uuid.uuid4),
        sa.Column('oae_id', sa.UUID(as_uuid=True), nullable=False),
        sa.Column('objetive', sa.Text, nullable=True),
        sa.Column('active', sa.Boolean(), nullable=True),
        sa.Column('created_at', sa.TIMESTAMP(), nullable=False),
        sa.Column('update_at', sa.TIMESTAMP(), nullable=False),
        sa.Column('deleted_at', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['oae_id'], ['oae.id'], name='oae_id_fkey'),
        schema='plan'
    )


def downgrade():
    op.drop_table('oae_objetives', schema='plan')
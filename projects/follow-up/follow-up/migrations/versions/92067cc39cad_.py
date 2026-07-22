"""empty message

Revision ID: 92067cc39cad
Revises: e8227cde0c67
Create Date: 2025-03-05 17:59:47.288419

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '92067cc39cad'
down_revision = 'e8227cde0c67'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('audit',
        sa.Column('id', sa.BigInteger(), primary_key=True, nullable=False, autoincrement=True),
        sa.Column('section', sa.String(length=255), nullable=False),
        sa.Column('user_id', sa.UUID(), nullable=False),
        sa.Column('oae_id', sa.UUID(), nullable=False),
        sa.Column('period_id', sa.UUID(), nullable=True),
        sa.Column('affected_record', sa.UUID(), nullable=True),
        sa.Column('metadata', sa.JSON(), nullable=False),
        sa.Column('ip_address', sa.String(length=255), nullable=True),
        sa.Column('active', sa.Boolean(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('update_at', sa.DateTime(), nullable=False),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True)
        )


def downgrade():
    op.drop_table('audit')

"""empty message

Revision ID: 4aea74aad27d
Revises: 1b4f82b4acdf
Create Date: 2026-04-01 11:22:14.890472

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '4aea74aad27d'
down_revision = '1b4f82b4acdf'
branch_labels = None
depends_on = None


def upgrade():
    op.execute('CREATE EXTENSION IF NOT EXISTS "uuid-ossp";')
    op.create_table(
            'otf',
            sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('uuid_generate_v4()')),
            sa.Column('title', sa.Text(), nullable=False),
            sa.Column('body', sa.Text(), nullable=False),
            sa.Column('label', sa.String(length=100), nullable=True),
            sa.Column('stage', sa.Integer(), server_default='1', nullable=True),
            sa.Column('law_id', postgresql.UUID(as_uuid=True), nullable=True),
            sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=False),
            sa.Column('active', sa.Boolean(), server_default='true', nullable=True),
            sa.Column('created_at', sa.DateTime(), nullable=False),
            sa.Column('update_at', sa.DateTime(), nullable=False),
            sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
            schema='public'
        )

def downgrade():
    op.drop_table('otf', schema='public')

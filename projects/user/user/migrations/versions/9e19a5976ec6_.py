"""empty message

Revision ID: 9e19a5976ec6
Revises: 1e4209559b8b
Create Date: 2025-06-10 10:54:15.906268

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '9e19a5976ec6'
down_revision = '1e4209559b8b'
branch_labels = None
depends_on = None


def upgrade():
    op.execute('CREATE EXTENSION IF NOT EXISTS "uuid-ossp";')
    op.execute('DROP TABLE IF EXISTS automatic_notifications')
    op.create_table(
        'automatic_notifications',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, nullable=False,  server_default=sa.text('uuid_generate_v4()')),
        sa.Column('subject', sa.String(255), nullable=False),
        sa.Column('body', sa.Text, nullable=False),
        sa.Column('label', sa.String(100), nullable=True),
        sa.Column('law_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('created_at', sa.String(255), nullable=True),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('update_at', sa.String(255), nullable=True),
        sa.Column('active', sa.Boolean(), nullable=True, server_default=sa.text('true')),
        sa.Column('deleted_at', sa.TIMESTAMP(timezone=True), nullable=True),
    )


def downgrade():
    op.drop_table('automatic_notifications')
"""empty message

Revision ID: dff933625e64
Revises: 4f98969aada0
Create Date: 2025-06-13 14:22:50.338713

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision = 'dff933625e64'
down_revision = '4f98969aada0'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'notifications',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, nullable=False, server_default=sa.text('uuid_generate_v4()')),
        sa.Column('subject', sa.String(length=255), nullable=False),
        sa.Column('body', sa.Text, nullable=False),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('law_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('profiles', sa.Text, nullable=True),
        sa.Column('created_at', sa.String(length=255), nullable=True),
        sa.Column('update_at', sa.String(length=255), nullable=True),
        sa.Column('active', sa.Boolean, nullable=True, server_default=sa.text('true')),
        sa.Column('deleted_at', sa.TIMESTAMP(timezone=True), nullable=True)
    )


def downgrade():
    op.drop_table('notifications')

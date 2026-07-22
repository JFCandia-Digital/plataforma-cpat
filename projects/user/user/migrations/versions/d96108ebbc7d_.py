"""empty message

Revision ID: d96108ebbc7d
Revises: dff933625e64
Create Date: 2025-06-13 14:55:42.858059

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'd96108ebbc7d'
down_revision = 'dff933625e64'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'recipients',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('user_id', sa.UUID(), nullable=False),
        sa.Column('notification_id', sa.UUID(), nullable=False),
        sa.Column('active', sa.Boolean(), nullable=True, server_default=sa.text('true')),
        sa.Column('created_at', sa.String(length=255), nullable=True),
        sa.Column('update_at', sa.String(length=255), nullable=True),
        sa.Column('deleted_at', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint('id', name='recipients_pkey')
    )


def downgrade():
    op.drop_table('recipients')
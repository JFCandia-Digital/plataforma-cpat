"""empty message

Revision ID: aa1cb903bf05
Revises: 12742a390a2e
Create Date: 2025-06-02 10:27:03.810782

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'aa1cb903bf05'
down_revision = '12742a390a2e'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'automatic_notifications',
        sa.Column('id', sa.Integer, primary_key=True, autoincrement=True),
        sa.Column('subject', sa.String(length=255), nullable=False),
        sa.Column('body', sa.Text, nullable=False),
        sa.Column('from_id', sa.Integer, nullable=True),
        sa.Column('template_id', sa.Integer, nullable=True),
        sa.Column('created_at', sa.String(length=255), nullable=False),
        sa.Column('send_date', sa.String(length=255), nullable=True),
        sa.Column('updated_by', sa.Integer, nullable=False),
        sa.Column('update_at', sa.String(length=255), nullable=False),
        sa.Column('active', sa.Boolean, nullable=False),
        sa.Column('profile_destination', sa.String(length=255), nullable=True),
        sa.Column('deleted_at', sa.TIMESTAMP(timezone=True), nullable=True)
    )


def downgrade():
    op.drop_table('automatic_notifications')


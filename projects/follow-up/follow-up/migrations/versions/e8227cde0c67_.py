"""empty message

Revision ID: e8227cde0c67
Revises: 44dede4ecdf1
Create Date: 2025-02-28 15:13:00.512242

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'e8227cde0c67'
down_revision = '44dede4ecdf1'
branch_labels = None
depends_on = None


def upgrade():
    op.drop_column('responses', 'rut')
    op.add_column('question', sa.Column('order_question', sa.Integer(), nullable=False, server_default='0'))


def downgrade():
    op.add_column('responses', sa.Column('rut', sa.Integer(), nullable=False))
    op.drop_column('question', 'order_question')



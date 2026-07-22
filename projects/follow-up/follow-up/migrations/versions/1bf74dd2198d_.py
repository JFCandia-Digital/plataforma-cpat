"""empty message

Revision ID: 1bf74dd2198d
Revises: 9fe75ea0b98a
Create Date: 2025-04-22 10:27:54.974579

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '1bf74dd2198d'
down_revision = '9fe75ea0b98a'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('question', sa.Column('uploap_template', sa.String(length=250), nullable=True))


def downgrade():
    op.drop_column('question', 'uploap_template')

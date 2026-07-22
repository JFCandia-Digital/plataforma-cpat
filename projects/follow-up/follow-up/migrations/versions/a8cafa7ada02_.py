"""empty message

Revision ID: a8cafa7ada02
Revises: 24cd561a4b51
Create Date: 2025-06-24 12:14:26.766715

"""
from alembic import op


# revision identifiers, used by Alembic.
revision = 'a8cafa7ada02'
down_revision = '24cd561a4b51'
branch_labels = None
depends_on = None


def upgrade():
    op.alter_column('question', 'editable', new_column_name='read_only')


def downgrade():
    op.alter_column('question', 'read_only', new_column_name='editable')
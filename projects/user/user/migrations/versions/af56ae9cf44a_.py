"""empty message

Revision ID: af56ae9cf44a
Revises: 53a196736af1
Create Date: 2025-07-11 09:12:53.849328

"""
from alembic import op


# revision identifiers, used by Alembic.
revision = 'af56ae9cf44a'
down_revision = '53a196736af1'
branch_labels = None
depends_on = None


def upgrade():
    op.alter_column('reports', 'order', new_column_name='sequence')

def downgrade():
    op.alter_column('reports', 'sequence', new_column_name='order')

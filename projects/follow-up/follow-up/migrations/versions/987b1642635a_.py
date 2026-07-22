"""empty message

Revision ID: 987b1642635a
Revises: 1bbb98ee0fe4
Create Date: 2025-04-16 17:57:55.274404

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '987b1642635a'
down_revision = '1bbb98ee0fe4'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('form', sa.Column('sequence', sa.Integer(), nullable=True, default=None))

def downgrade():
    op.drop_column('form', 'sequence')


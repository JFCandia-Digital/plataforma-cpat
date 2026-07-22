"""empty message

Revision ID: d905e5fb4d56
Revises: a7c842fcf934
Create Date: 2025-06-24 18:01:13.600703

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'd905e5fb4d56'
down_revision = 'a7c842fcf934'
branch_labels = None
depends_on = None


def upgrade():
    op.alter_column('notifications', 'law_id', type_=sa.Text(), nullable=True)

def downgrade():
    pass

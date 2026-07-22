"""empty message

Revision ID: 1e4209559b8b
Revises: e86f6d77e2b6
Create Date: 2025-06-06 16:42:04.804650

"""
from alembic import op
import sqlalchemy as sa
import sqlalchemy.dialects.postgresql as pg

# revision identifiers, used by Alembic.
revision = '1e4209559b8b'
down_revision = 'e86f6d77e2b6'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('automatic_notifications', sa.Column('law_id', pg.UUID(), nullable=True))

def downgrade():
    pass

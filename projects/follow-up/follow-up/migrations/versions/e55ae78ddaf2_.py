"""empty message

Revision ID: e55ae78ddaf2
Revises: 42c4cdad3f31
Create Date: 2026-04-16 12:13:33.673127

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'e55ae78ddaf2'
down_revision = '42c4cdad3f31'
branch_labels = None
depends_on = None


def upgrade():
    op.execute(""" ALTER TABLE plan.initiatives_oaes RENAME COLUMN completed_implement TO completed_single; """)


def downgrade():
    op.execute(""" ALTER TABLE plan.initiatives_oaes RENAME COLUMN completed_single TO completed_implement; """)


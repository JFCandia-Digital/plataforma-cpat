"""empty message

Revision ID: eae7af69d2be
Revises: 0271f7225dca
Create Date: 2026-03-27 12:00:34.840599

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'eae7af69d2be'
down_revision = '0271f7225dca'
branch_labels = None
depends_on = None


def upgrade():
    op.execute(""" ALTER TABLE plan.initiatives_oaes ADD completed_implement boolean DEFAULT false NULL; """)


def downgrade():
    op.execute(""" ALTER TABLE plan.initiatives_oaes DROP COLUMN IF EXISTS completed_implement; """)


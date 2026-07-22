"""empty message

Revision ID: 889386ed4d2b
Revises: 44160c655b0d
Create Date: 2026-03-11 11:51:22.700716

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '889386ed4d2b'
down_revision = '44160c655b0d'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("DROP TABLE IF EXISTS public.implementation_results CASCADE")

def downgrade():
    pass

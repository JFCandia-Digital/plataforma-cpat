"""empty message

Revision ID: 14532c4f074d
Revises: 7efc3760f922
Create Date: 2026-01-21 15:49:30.212878

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '14532c4f074d'
down_revision = '7efc3760f922'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("DROP TABLE IF EXISTS public.extraordinary_periods_initiatives CASCADE;")
    op.execute("DROP TABLE IF EXISTS public.period_initiative_oae_group CASCADE;")
    op.execute("DROP TABLE IF EXISTS public.extraordinary_period CASCADE;")
    op.execute("DROP TABLE IF EXISTS public.oae_group CASCADE;")

def downgrade():
    pass

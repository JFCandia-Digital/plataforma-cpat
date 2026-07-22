"""empty message

Revision ID: d80ad964b253
Revises: eae7af69d2be
Create Date: 2026-03-27 12:47:56.867808

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'd80ad964b253'
down_revision = 'eae7af69d2be'
branch_labels = None
depends_on = None


def upgrade():
    op.execute (""" ALTER TABLE plan.subdimensions_scores_oaes ADD year_prioritization int4 NULL; """)

    op.execute(""" UPDATE plan.subdimensions_scores_oaes set year_prioritization=2025; """)


def downgrade():
    pass

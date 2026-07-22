"""empty message

Revision ID: 6c60a2fa691e
Revises: 9f852f3a8d9e
Create Date: 2026-06-30 16:20:22.209159

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '6c60a2fa691e'
down_revision = '9f852f3a8d9e'
branch_labels = None
depends_on = None


def upgrade():
    op.execute(""" ALTER TABLE plan.subdimensions_scores_oaes ADD old_prioritization bool NOT NULL DEFAULT false; """)


def downgrade():
    op.execute(""" ALTER TABLE plan.subdimensions_scores_oaes DROP COLUMN old_prioritization; """)

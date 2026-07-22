"""empty message

Revision ID: 44160c655b0d
Revises: 86747f888342
Create Date: 2026-03-10 18:06:57.701667

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '44160c655b0d'
down_revision = '86747f888342'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
        ALTER TABLE plan.activities_milestones ADD COLUMN postponed BOOLEAN DEFAULT NULL """)

    op.execute("""
        ALTER TABLE plan.activities_milestones ADD COLUMN prev_mil_date TIMESTAMP WITHOUT TIME ZONE DEFAULT NULL """)

def downgrade():
    op.execute("ALTER TABLE plan.activities_milestones DROP COLUMN IF EXISTS postponed")
    op.execute("ALTER TABLE plan.activities_milestones DROP COLUMN IF EXISTS prev_mil_date")

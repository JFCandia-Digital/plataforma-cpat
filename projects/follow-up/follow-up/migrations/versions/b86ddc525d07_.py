"""empty message

Revision ID: b86ddc525d07
Revises: f6101ec86a04
Create Date: 2026-03-25 12:58:47.260678

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'b86ddc525d07'
down_revision = 'f6101ec86a04'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
        ALTER TABLE plan.activities_milestones 
        ADD COLUMN IF NOT EXISTS completed boolean DEFAULT false NULL;
    """)

    op.execute("""
        ALTER TABLE plan.activities_milestones 
        DROP COLUMN IF EXISTS status;
    """)

def downgrade():
    pass

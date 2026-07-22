"""empty message

Revision ID: bd3d066d3ad3
Revises: 23fe126bf8ab
Create Date: 2025-11-27 10:16:50.668262

"""
from alembic import op


# revision identifiers, used by Alembic.
revision = 'bd3d066d3ad3'
down_revision = '23fe126bf8ab'
branch_labels = None
depends_on = None


def upgrade():
    op.execute(""" DROP TABLE IF EXISTS reports """)
    op.execute(""" DROP TABLE IF EXISTS reports_profiles """)

def downgrade():
    pass

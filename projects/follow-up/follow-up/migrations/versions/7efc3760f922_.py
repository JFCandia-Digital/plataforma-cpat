"""empty message

Revision ID: 7efc3760f922
Revises: 78d6c9eeeb3e
Create Date: 2026-01-21 14:38:20.666212

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '7efc3760f922'
down_revision = '78d6c9eeeb3e'
branch_labels = None
depends_on = None


def upgrade():
    op.execute(""" ALTER TABLE period ADD COLUMN stages JSONB NULL; """)

def downgrade():
    op.execute(""" ALTER TABLE period DROP COLUMN stages; """)

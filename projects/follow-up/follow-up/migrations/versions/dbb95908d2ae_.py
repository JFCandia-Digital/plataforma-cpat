"""empty message

Revision ID: dbb95908d2ae
Revises: 01578a2a5137
Create Date: 2025-06-12 11:01:18.135313

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = 'dbb95908d2ae'
down_revision = '01578a2a5137'
branch_labels = None
depends_on = None


def upgrade():

    op.execute('ALTER TABLE question ADD COLUMN IF NOT EXISTS parent_id TEXT DEFAULT NULL;')
    op.execute('ALTER TABLE question ADD COLUMN IF NOT EXISTS clonable BOOL DEFAULT False;')
    op.execute('ALTER TABLE question ADD COLUMN IF NOT EXISTS group_id TEXT DEFAULT NULL;')

    op.execute('ALTER TABLE item ADD COLUMN IF NOT EXISTS child_load BOOL DEFAULT False;')
    op.execute('ALTER TABLE item ADD COLUMN IF NOT EXISTS child_structure TEXT DEFAULT NULL;')

def downgrade():
    pass


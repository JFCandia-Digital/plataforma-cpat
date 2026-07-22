"""empty message

Revision ID: 5e7bffb1c339
Revises: d905e5fb4d56
Create Date: 2025-06-25 11:42:56.558557

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '5e7bffb1c339'
down_revision = 'd905e5fb4d56'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""ALTER TABLE public.oae ADD codigo_dipres varchar NULL;""")


def downgrade():
    op.execute("""ALTER TABLE public.oae DROP COLUMN codigo_dipres;""")
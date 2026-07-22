"""empty message

Revision ID: feac947eeb26
Revises: a8cafa7ada02
Create Date: 2025-06-25 12:18:59.555858

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = 'feac947eeb26'
down_revision = 'a8cafa7ada02'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""ALTER TABLE public.oae ADD codigo_dipres varchar NULL;""")

def downgrade():
    op.execute("""ALTER TABLE public.oae DROP COLUMN codigo_dipres;""")
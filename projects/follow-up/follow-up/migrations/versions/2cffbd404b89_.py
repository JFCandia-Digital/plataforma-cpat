"""empty message

Revision ID: 2cffbd404b89
Revises: 8d4586ab619b
Create Date: 2025-03-26 13:01:24.542458

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '2cffbd404b89'
down_revision = '8d4586ab619b'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""ALTER TABLE public.item DROP COLUMN sequence;""")
    op.execute("""ALTER TABLE public.item ADD "sequence" serial;""")


def downgrade():
    pass

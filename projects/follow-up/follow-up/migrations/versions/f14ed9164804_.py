"""empty message

Revision ID: f14ed9164804
Revises: 55e539cba821
Create Date: 2025-04-04 11:38:13.536820

"""
from alembic import op

# revision identifiers, used by Alembic.
revision = 'f14ed9164804'
down_revision = '55e539cba821'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""ALTER TABLE public.question ALTER COLUMN weighing TYPE decimal(10, 1);""")


def downgrade():
    op.execute("""ALTER TABLE public.question ALTER COLUMN weighing TYPE int4 USING weighing::int4;""")


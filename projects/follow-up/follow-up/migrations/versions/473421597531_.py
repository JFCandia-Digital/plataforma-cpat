"""empty message

Revision ID: 473421597531
Revises: 158e175d85bf
Create Date: 2026-07-09 11:14:14.957448

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '473421597531'
down_revision = '158e175d85bf'
branch_labels = None
depends_on = None


def upgrade():
    op.execute(""" ALTER TABLE public.form_oae_weighing ADD COLUMN last_updated timestamp DEFAULT null; """)


def downgrade():
    op.execute("""  ALTER TABLE public.form_oae_weighing DROP COLUMN last_updated """)

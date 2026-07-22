"""empty message

Revision ID: 962e47458318
Revises: 875aabb81737
Create Date: 2026-05-29 16:31:33.410701

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '962e47458318'
down_revision = '875aabb81737'
branch_labels = None
depends_on = None


def upgrade():
    op.execute(""" ALTER TABLE public.oae ADD colaboradores int4 default NULL; """)


def downgrade():
    op.execute(""" ALTER TABLE public.oae DROP COLUMN IF EXISTS colaboradores; """)

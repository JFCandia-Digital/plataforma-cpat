"""empty message

Revision ID: d7fb234243b0
Revises: de75fbb3a0f9
Create Date: 2026-06-01 15:14:34.787015

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'd7fb234243b0'
down_revision = 'de75fbb3a0f9'
branch_labels = None
depends_on = None


def upgrade():
    op.execute(""" ALTER TABLE public.generated_files ADD stage varchar NOT NULL; """)


def downgrade():
    op.execute(""" ALTER TABLE public.generated_files DROP COLUMN stage; """)


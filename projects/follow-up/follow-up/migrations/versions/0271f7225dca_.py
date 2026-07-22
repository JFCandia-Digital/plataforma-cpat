"""empty message

Revision ID: 0271f7225dca
Revises: 2301abad8c38
Create Date: 2026-03-27 09:31:00.465130

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '0271f7225dca'
down_revision = '2301abad8c38'
branch_labels = None
depends_on = None


def upgrade():
    op.execute(""" ALTER TABLE public.form ADD stage int DEFAULT 1 NULL; """)


def downgrade():
    op.execute(""" ALTER TABLE public.form DROP COLUMN IF EXISTS stage; """)

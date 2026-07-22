"""empty message

Revision ID: bd4af958a010
Revises: 06c9dc584d39
Create Date: 2026-03-03 17:13:08.725815

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'bd4af958a010'
down_revision = '06c9dc584d39'
branch_labels = None
depends_on = None


def upgrade():
    op.execute (""" ALTER TABLE public.implementation_results ADD COLUMN IF NOT EXISTS updated_by UUID NOT NULL; """)


def downgrade():
    op.execute(""" ALTER TABLE public.implementation_results DROP COLUMN updated_by; """);

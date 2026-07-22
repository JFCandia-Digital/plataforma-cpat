"""empty message

Revision ID: 8302b7226e77
Revises: af2f1a4fcc5b
Create Date: 2026-06-08 11:43:38.558073

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '8302b7226e77'
down_revision = 'af2f1a4fcc5b'
branch_labels = None
depends_on = None


def upgrade():
    op.execute(""" ALTER TABLE public.form DROP CONSTRAINT form_initiative_id_key; """)


def downgrade():
    op.execute(""" ALTER TABLE public.form ADD CONSTRAINT form_initiative_id_key UNIQUE (initiative_id); """)

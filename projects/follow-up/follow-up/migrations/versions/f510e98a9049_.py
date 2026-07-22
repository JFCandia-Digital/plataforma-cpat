"""empty message

Revision ID: f510e98a9049
Revises: 14532c4f074d
Create Date: 2026-01-21 17:58:53.147246

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'f510e98a9049'
down_revision = '14532c4f074d'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("ALTER FUNCTION public.get_law_full(text, uuid) RENAME TO f_get_law_full;")
    
    op.execute("""
        ALTER FUNCTION public.insert_period_subgroup(uuid, _text, _text, _text)  RENAME TO f_insert_period_subgroup; """)

def downgrade():
    op.execute("ALTER FUNCTION public.f_get_law_full(text, uuid) RENAME TO get_law_full;")
    
    op.execute("""
        ALTER FUNCTION public.f_insert_period_subgroup(uuid, _text, _text, _text)  RENAME TO insert_period_subgroup; """)
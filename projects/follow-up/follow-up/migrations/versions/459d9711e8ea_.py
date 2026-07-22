"""empty message

Revision ID: 459d9711e8ea
Revises: 4610f41bf0be
Create Date: 2026-05-28 12:35:18.583269

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '459d9711e8ea'
down_revision = '4610f41bf0be'
branch_labels = None
depends_on = None


def upgrade():
    op.execute(""" DROP FUNCTION IF EXISTS public.f_update_period_state(varchar, varchar); """)


def downgrade():
    pass

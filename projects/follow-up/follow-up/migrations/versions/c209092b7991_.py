"""empty message

Revision ID: c209092b7991
Revises: 14deb08e39c1
Create Date: 2025-04-14 10:47:22.962511

"""
from alembic import op


# revision identifiers, used by Alembic.
revision = 'c209092b7991'
down_revision = '14deb08e39c1'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
    DROP FUNCTION IF EXISTS public.f_period_state(varchar);
    """)


def downgrade():
    pass

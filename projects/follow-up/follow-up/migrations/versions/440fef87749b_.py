"""empty message

Revision ID: 440fef87749b
Revises: 67ddf16e8ca1
Create Date: 2025-04-14 10:40:59.577704

"""
from alembic import op


# revision identifiers, used by Alembic.
revision = '440fef87749b'
down_revision = '67ddf16e8ca1'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
    DROP FUNCTION IF EXISTS public.f_form_details(varchar, varchar);
    """)

def downgrade():
    pass

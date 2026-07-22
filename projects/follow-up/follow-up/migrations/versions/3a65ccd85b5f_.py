"""empty message

Revision ID: 3a65ccd85b5f
Revises: 440fef87749b
Create Date: 2025-04-14 10:42:22.432355

"""
from alembic import op


# revision identifiers, used by Alembic.
revision = '3a65ccd85b5f'
down_revision = '440fef87749b'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
    DROP TYPE IF EXISTS public.t_form_details;
    """)

def downgrade():
    pass
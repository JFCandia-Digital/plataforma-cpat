"""empty message

Revision ID: 2b0b8d8f54a2
Revises: d1989039b737
Create Date: 2025-04-14 10:37:11.765986

"""
from alembic import op


# revision identifiers, used by Alembic.
revision = '2b0b8d8f54a2'
down_revision = 'd1989039b737'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
    DROP FUNCTION IF EXISTS public.f_registry_percentage(varchar, varchar);
    """)

def downgrade():
    pass

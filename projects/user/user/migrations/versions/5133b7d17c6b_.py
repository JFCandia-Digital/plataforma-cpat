"""empty message

Revision ID: 5133b7d17c6b
Revises: dc331ada421e
Create Date: 2025-04-11 17:12:38.761683

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '5133b7d17c6b'
down_revision = 'dc331ada421e'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
    DROP FUNCTION IF EXISTS public.f_get_users(varchar, varchar);
    """)

def downgrade():
    pass

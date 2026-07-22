"""empty message

Revision ID: 9931a73d0003
Revises: 5da0fdb9a3a6
Create Date: 2025-02-14 10:23:23.149880

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '9931a73d0003'
down_revision = '5da0fdb9a3a6'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""ALTER TABLE public.oae ALTER COLUMN active SET DEFAULT false;""")
    op.execute("""ALTER TABLE public.permission ALTER COLUMN active SET DEFAULT false;""")
    op.execute("""ALTER TABLE public.role ALTER COLUMN active SET DEFAULT false;""")
    op.execute("""ALTER TABLE public.users ALTER COLUMN active SET DEFAULT false;""")
    op.execute("""ALTER TABLE public.roles_permissions ALTER COLUMN active SET DEFAULT false;""")
    op.execute("""ALTER TABLE public.users_oaes_roles ALTER COLUMN active SET DEFAULT false;""")
    op.execute("""ALTER TABLE public.resource ALTER COLUMN active SET DEFAULT false;""")


def downgrade():
    pass

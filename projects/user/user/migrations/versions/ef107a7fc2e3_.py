"""empty message

Revision ID: ef107a7fc2e3
Revises: bd3d066d3ad3
Create Date: 2025-11-28 10:33:28.676912

"""
from alembic import op


# revision identifiers, used by Alembic.
revision = 'ef107a7fc2e3'
down_revision = 'bd3d066d3ad3'
branch_labels = None
depends_on = None


def upgrade():
    op.execute(
        """
        DROP FUNCTION IF EXISTS public.f_current_user(varchar);
        """
    )


def downgrade():
    pass

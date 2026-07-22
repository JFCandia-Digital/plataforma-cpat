"""merge multiple heads

Revision ID: 6c6518f04928
Revises: 30bd53967f14, 517f5f30cdbe
Create Date: 2026-03-10 13:29:24.062877

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '6c6518f04928'
down_revision = ('30bd53967f14', '517f5f30cdbe')
branch_labels = None
depends_on = None


def upgrade():
    pass


def downgrade():
    pass

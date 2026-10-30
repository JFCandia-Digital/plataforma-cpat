"""0035 merge branches

Revision ID: cc5df9f838a5
Revises: bf4f2d0b05af, d47db49abb5c
Create Date: 2023-07-31 12:30:32.502030

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "cc5df9f838a5"
down_revision = ("bf4f2d0b05af", "d47db49abb5c")
branch_labels = None
depends_on = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass

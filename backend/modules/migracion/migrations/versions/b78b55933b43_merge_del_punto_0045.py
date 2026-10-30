"""merge del punto 0045

Revision ID: b78b55933b43
Revises: 1d4ac7c02be1, d723e16e8662
Create Date: 2023-08-09 18:05:49.101076

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "b78b55933b43"
down_revision = ("1d4ac7c02be1", "d723e16e8662")
branch_labels = None
depends_on = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass

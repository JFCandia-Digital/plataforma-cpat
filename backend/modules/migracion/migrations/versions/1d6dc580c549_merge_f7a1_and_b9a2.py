"""merge f7a1 and b9a2

Revision ID: 1d6dc580c549
Revises: f7418108c503, b9a29e03dca6
Create Date: 2023-11-30 17:54:21.377986

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "1d6dc580c549"
down_revision = ("f7418108c503", "b9a29e03dca6")
branch_labels = None
depends_on = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass

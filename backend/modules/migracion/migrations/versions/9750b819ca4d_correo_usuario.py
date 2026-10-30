"""Correo usuario

Revision ID: 9750b819ca4d
Revises: 381251c56daf
Create Date: 2023-06-20 11:33:20.692771

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "9750b819ca4d"
down_revision = "381251c56daf"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("usuarios", sa.Column("correo", sa.String, nullable=True), schema="cpat")


def downgrade() -> None:
    op.drop_column("usuarios", "correo", schema="cpat")

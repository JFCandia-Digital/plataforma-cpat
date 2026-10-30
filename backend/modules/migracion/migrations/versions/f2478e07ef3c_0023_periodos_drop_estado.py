"""0023_periodos_drop_estado

Revision ID: f2478e07ef3c
Revises: dd6835eda505
Create Date: 2023-07-13 11:51:09.891716

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "f2478e07ef3c"
down_revision = "dd6835eda505"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_column("periodos", "estado", schema="cpat")


def downgrade() -> None:
    op.add_column("periodos", sa.Column("estado", sa.String, nullable=True), schema="cpat")

"""0021 actualizacion periodos transacciones

Revision ID: 3d057de91042
Revises: e03f956a4a05
Create Date: 2023-07-12 17:02:55.803164

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "3d057de91042"
down_revision = "e03f956a4a05"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_column("periodos", "contexto", schema="cpat")

    op.add_column("periodos", sa.Column("transacciones", sa.Boolean, nullable=True), schema="cpat")


def downgrade() -> None:
    op.add_column("periodos", sa.Column("contexto", sa.String, nullable=True), schema="cpat")

    op.drop_column("periodos", "transacciones", schema="cpat")

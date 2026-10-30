"""transacciones_periodos

Revision ID: 07189b876c68
Revises: ac9b51a89058
Create Date: 2023-08-14 11:43:06.114447

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "07189b876c68"
down_revision = "ac9b51a89058"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("DELETE FROM cpat.archivo_transacciones;")
    op.add_column("archivo_transacciones", sa.Column("periodo_id", sa.Integer, nullable=True), schema="cpat")


def downgrade() -> None:
    op.execute("DELETE FROM cpat.archivo_transacciones;")
    op.drop_column("archivo_transacciones", "periodo_id", schema="cpat")

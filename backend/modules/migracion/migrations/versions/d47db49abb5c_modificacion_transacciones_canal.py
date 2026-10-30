"""modificacion_transacciones_canal

Revision ID: d47db49abb5c
Revises: c9e144a513c7
Create Date: 2023-07-28 16:30:37.031409

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "d47db49abb5c"
down_revision = "c9e144a513c7"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("DELETE FROM cpat.transacciones;")
    op.drop_column("transacciones", "canal", schema="cpat")
    op.add_column("transacciones", sa.Column("canal", sa.Integer, nullable=False), schema="cpat")
    op.create_primary_key(
        "transacciones_pkey", "transacciones", ["codigo_procedimiento", "oae", "canal", "anio", "mes"], schema="cpat"
    )


def downgrade() -> None:
    op.execute("DELETE FROM cpat.transacciones;")
    op.drop_column("transacciones", "canal", schema="cpat")
    op.add_column("transacciones", sa.Column("canal", sa.String(30), nullable=False), schema="cpat")
    op.create_primary_key(
        "transacciones_pkey", "transacciones", ["codigo_procedimiento", "oae", "canal", "anio", "mes"], schema="cpat"
    )

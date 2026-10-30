"""modificacion_transacciones

Revision ID: c9e144a513c7
Revises: 2ad1d11acdcd
Create Date: 2023-07-28 16:03:46.869666

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "c9e144a513c7"
down_revision = "2ad1d11acdcd"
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

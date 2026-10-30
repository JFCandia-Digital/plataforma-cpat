"""Cambio tabla transacciones

Revision ID: e8bb09a406f2
Revises: d2fce34891ce
Create Date: 2023-06-20 17:49:15.504712

"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID

# revision identifiers, used by Alembic.
revision = "e8bb09a406f2"
down_revision = "d2fce34891ce"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_table("transacciones", schema="cpat")

    op.create_table(
        "transacciones",
        sa.Column("id", UUID()),
        sa.Column("codigo_procedimiento", sa.String, primary_key=True),
        sa.Column("nombre_procedimiento", sa.String(255), nullable=True),
        sa.Column("oae", sa.Integer, sa.ForeignKey("cpat.instituciones.id"), primary_key=True),
        sa.Column("canal", sa.String, primary_key=True),
        sa.Column("anio", sa.Integer, primary_key=True),
        sa.Column("mes", sa.Integer, sa.ForeignKey("cpat.calendario.id"), primary_key=True),
        sa.Column("cantidad", sa.Integer, nullable=False),
        sa.Column("fecha_creacion", sa.DateTime, nullable=False),
        sa.Column("fecha_actualizacion", sa.DateTime, nullable=False),
        schema="cpat",
    )


def downgrade() -> None:

    op.drop_table("transacciones", schema="cpat")

    op.create_table(
        "transacciones",
        sa.Column("id", UUID()),
        sa.Column("codigo_procedimiento", sa.String, primary_key=True),
        sa.Column("nombre_procedimiento", sa.String(255), nullable=True),
        sa.Column("oae", sa.Integer, sa.ForeignKey("cpat.instituciones.id"), primary_key=True),
        sa.Column("canal", sa.Integer, primary_key=True),
        sa.Column("anio", sa.Integer, primary_key=True),
        sa.Column("mes", sa.Integer, sa.ForeignKey("cpat.calendario.id"), primary_key=True),
        sa.Column("cantidad", sa.Integer, nullable=False),
        sa.Column("fecha_creacion", sa.DateTime, nullable=False),
        sa.Column("fecha_actualizacion", sa.DateTime, nullable=False),
        schema="cpat",
    )

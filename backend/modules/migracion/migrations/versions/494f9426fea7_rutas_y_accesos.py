"""rutas y accesos

Revision ID: 494f9426fea7
Revises: 4a8d92b9e470
Create Date: 2023-06-12 16:45:54.854101

"""

from alembic import op
import sqlalchemy as sa
from utils import load_data, correct_bool


# revision identifiers, used by Alembic.
revision = "494f9426fea7"
down_revision = "4a8d92b9e470"
branch_labels = None
depends_on = None


def upgrade() -> None:
    rutas = op.create_table(
        "rutas",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("dominio", sa.String, nullable=False),
        sa.Column("ruta", sa.String, nullable=False),
        schema="cpat",
    )
    op.create_unique_constraint("unq_dominios", "rutas", ["dominio"], schema="cpat")

    accesos = op.create_table(
        "accesos",
        sa.Column("perfil_id", sa.Integer, sa.ForeignKey("cpat.perfiles.id"), primary_key=True),
        sa.Column("dominio", sa.Integer, sa.ForeignKey("cpat.rutas.id"), primary_key=True),
        sa.Column("lectura", sa.Boolean, default=False),
        sa.Column("escritura", sa.Boolean, default=False),
        sa.Column("modificacion", sa.Boolean, default=False),
        sa.Column("eliminacion", sa.Boolean, default=False),
        schema="cpat",
    )

    data = load_data("sql_scripts/data/rutas.csv")
    op.bulk_insert(rutas, data)

    data = load_data("sql_scripts/data/accesos.csv")
    data = correct_bool(data, "lectura")
    data = correct_bool(data, "escritura")
    data = correct_bool(data, "modificacion")
    data = correct_bool(data, "eliminacion")
    op.bulk_insert(accesos, data)


def downgrade() -> None:

    op.drop_table("accesos", schema="cpat")

    op.drop_table("rutas", schema="cpat")

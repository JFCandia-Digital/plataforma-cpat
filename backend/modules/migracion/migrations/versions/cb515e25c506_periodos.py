"""periodos

Revision ID: cb515e25c506
Revises: 494f9426fea7
Create Date: 2023-06-12 16:57:52.143266

"""

from alembic import op
import sqlalchemy as sa
from utils import load_data, correct_bool

# revision identifiers, used by Alembic.
revision = "cb515e25c506"
down_revision = "494f9426fea7"
branch_labels = None
depends_on = None


def upgrade() -> None:
    periodos = op.create_table(
        "periodos",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("nombre", sa.String, nullable=False),
        sa.Column("fecha_inicio", sa.DateTime, nullable=False),
        sa.Column("fecha_fin", sa.DateTime, nullable=False),
        sa.Column("estado", sa.String, nullable=False),
        sa.Column("habilitado", sa.Boolean, nullable=False),
        sa.Column("contexto", sa.String, nullable=False),
        sa.Column("excepcion", sa.Boolean, nullable=False),
        sa.Column("creador", sa.Integer, nullable=False),
        sa.Column("descripcion", sa.String, nullable=False),
        schema="cpat",
    )

    periodos_inst = op.create_table(
        "periodos_instituciones",
        sa.Column("periodo_id", sa.Integer, sa.ForeignKey("cpat.periodos.id"), primary_key=True),
        sa.Column("oae_id", sa.Integer, sa.ForeignKey("cpat.instituciones.id"), primary_key=True),
        sa.Column("habilitado", sa.Boolean, nullable=False),
        schema="cpat",
    )

    data = load_data("sql_scripts/data/periodos.csv")
    data = correct_bool(data, "habilitado")
    data = correct_bool(data, "excepcion")
    op.bulk_insert(periodos, data)

    data = load_data("sql_scripts/data/periodos_instituciones.csv")
    data = correct_bool(data, "habilitado")
    op.bulk_insert(periodos_inst, data)


def downgrade() -> None:

    op.drop_table("periodos_instituciones", schema="cpat")

    op.drop_table("periodos", schema="cpat")

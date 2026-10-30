"""actualizacion_periodos

Revision ID: ac280be15b00
Revises: 49839c18bd59
Create Date: 2023-06-27 12:03:41.843895

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "ac280be15b00"
down_revision = "49839c18bd59"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("periodos", sa.Column("perfil_cierre", sa.Integer, nullable=True), schema="cpat")

    op.add_column("periodos_instituciones", sa.Column("estado", sa.String, nullable=True), schema="cpat")

    preguntas_deshabilitadas = op.create_table(
        "preguntas_deshabilitadas",
        sa.Column("periodo_id", sa.Integer, sa.ForeignKey("cpat.periodos.id"), primary_key=True),
        sa.Column("pregunta_id", sa.Integer, sa.ForeignKey("cpat.preguntas.id_pregunta"), primary_key=True),
        schema="cpat",
    )


def downgrade() -> None:
    op.drop_column("periodos", "perfil_cierre", schema="cpat")

    op.drop_column("periodos_instituciones", "estado", schema="cpat")

    op.drop_table("preguntas_deshabilitadas", schema="cpat")

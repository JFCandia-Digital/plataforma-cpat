"""modificacion pa y respuestas

Revision ID: d2fce34891ce
Revises: 9750b819ca4d
Create Date: 2023-06-20 13:12:26.989760

"""

from alembic import op
import sqlalchemy as sa
from utils import load_data, correct_bool, normalize_null


# revision identifiers, used by Alembic.
revision = "d2fce34891ce"
down_revision = "9750b819ca4d"
branch_labels = None
depends_on = None


def upgrade() -> None:

    op.drop_table("respuestas", schema="cpat")
    op.drop_table("procedimiento_administrativo", schema="cpat")

    op.create_table(
        "procedimiento_administrativo",
        sa.Column("codigo_procedimiento", sa.String, primary_key=True),
        sa.Column("nombre_proceso_administrativo", sa.String, nullable=True),
        sa.Column("tipo_procedimiento", sa.String, nullable=True),
        sa.Column("id_institucion", sa.Integer, sa.ForeignKey("cpat.instituciones.id")),
        sa.Column("activo", sa.Boolean, nullable=True),
        sa.Column("estado", sa.String, nullable=True),
        sa.Column("descripcion", sa.String, nullable=True),
        sa.Column("fecha_creacion", sa.DateTime, nullable=True),
        sa.Column("fecha_actualizacion", sa.DateTime, nullable=True),
        schema="cpat",
    )

    op.create_table(
        "respuestas",
        sa.Column(
            "codigo_procedimiento", sa.String, sa.ForeignKey("cpat.procedimiento_administrativo.codigo_procedimiento")
        ),
        sa.Column("id_pregunta", sa.Integer, sa.ForeignKey("cpat.preguntas.id_pregunta")),
        sa.Column("id_alternativa", sa.Integer, sa.ForeignKey("cpat.alternativas.id_alternativa")),
        sa.Column("metadata", sa.String, nullable=True),
        sa.Column("rut_creador", sa.Integer, sa.ForeignKey("cpat.usuarios.rut")),
        sa.Column("fecha_creacion", sa.DateTime, nullable=False),
        sa.Column("fecha_actualizacion", sa.DateTime, nullable=False),
        schema="cpat",
    )


def downgrade() -> None:

    op.drop_table("respuestas", schema="cpat")
    op.drop_table("procedimiento_administrativo", schema="cpat")

    op.create_table(
        "respuestas",
        sa.Column(
            "codigo_procedimiento", sa.Integer, sa.ForeignKey("cpat.procedimiento_administrativo.codigo_procedimiento")
        ),
        sa.Column("id_pregunta", sa.Integer, sa.ForeignKey("cpat.preguntas.id_pregunta")),
        sa.Column("id_alternativa", sa.Integer, sa.ForeignKey("cpat.alternativas.id_alternativa")),
        sa.Column("metadata", sa.String, nullable=True),
        sa.Column("rut_creador", sa.Integer, sa.ForeignKey("cpat.usuarios.rut")),
        sa.Column("fecha_creacion", sa.DateTime, nullable=False),
        sa.Column("fecha_actualizacion", sa.DateTime, nullable=False),
        schema="cpat",
    )

    op.create_table(
        "procedimiento_administrativo",
        sa.Column("codigo_procedimiento", sa.Integer, primary_key=True),
        sa.Column("nombre_proceso_administrativo", sa.String, nullable=True),
        sa.Column("tipo_procedimiento", sa.String, nullable=True),
        sa.Column("id_institucion", sa.Integer, sa.ForeignKey("cpat.instituciones.id")),
        sa.Column("activo", sa.Boolean, nullable=True),
        sa.Column("estado", sa.String, nullable=True),
        sa.Column("descripcion", sa.String, nullable=True),
        sa.Column("fecha_creacion", sa.DateTime, nullable=True),
        sa.Column("fecha_actualizacion", sa.DateTime, nullable=True),
        schema="cpat",
    )

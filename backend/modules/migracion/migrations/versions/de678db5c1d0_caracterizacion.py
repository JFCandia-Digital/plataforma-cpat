"""caracterizacion

Revision ID: de678db5c1d0
Revises: c2eecac3a261
Create Date: 2023-06-12 18:03:53.190280

"""

from alembic import op
import sqlalchemy as sa
from utils import load_data, correct_bool, normalize_null, normaliza_value_null


# revision identifiers, used by Alembic.
revision = "de678db5c1d0"
down_revision = "c2eecac3a261"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "acciones",
        sa.Column("id_accion", sa.Integer, primary_key=True),
        sa.Column("nombre_sistema", sa.String, nullable=False),
        schema="cpat",
    )

    tipo_procedimiento = op.create_table(
        "tipo_procedimiento",
        sa.Column("id_tipo_procedimiento", sa.Integer, primary_key=True),
        sa.Column("nombre_registro", sa.String, nullable=False),
        sa.Column("descripcion", sa.String, nullable=False),
        sa.Column("activo", sa.Boolean, nullable=False),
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

    preguntas = op.create_table(
        "preguntas",
        sa.Column("id_pregunta", sa.Integer, primary_key=True),
        sa.Column("pregunta", sa.String, nullable=True),
        sa.Column("tooltip_descripcion", sa.String, nullable=True),
        sa.Column("id_tipo_respuesta", sa.Integer, nullable=True),
        sa.Column("tipo_validacion", sa.String, nullable=True),
        sa.Column("activo", sa.Boolean, nullable=True),
        sa.Column("id_pregunta_padre", sa.Integer, nullable=True),
        sa.Column("seccion", sa.String, nullable=True),
        sa.Column("etiqueta_pregunta", sa.String, nullable=True),
        sa.Column("id_integracion", sa.Integer, nullable=True),
        sa.Column("aplicacion", sa.String, nullable=True),
        sa.Column("fecha_creacion", sa.DateTime, nullable=True),
        sa.Column("fecha_actualizacion", sa.DateTime, nullable=True),
        sa.Column("tipo_respuesta_render", sa.String, nullable=True),
        schema="cpat",
    )

    alternativas = op.create_table(
        "alternativas",
        sa.Column("id_pregunta", sa.Integer, sa.ForeignKey("cpat.preguntas.id_pregunta")),
        sa.Column("id_alternativa", sa.Integer, primary_key=True),
        sa.Column("labels", sa.String, nullable=True),
        sa.Column("institucion", sa.String),
        sa.Column("id_accion", sa.Integer, sa.ForeignKey("cpat.acciones.id_accion")),
        sa.Column("carga_hijo", sa.Boolean),
        sa.Column("id_siguiente_pregunta", sa.Integer, sa.ForeignKey("cpat.preguntas.id_pregunta")),
        sa.Column("descripcion", sa.String),
        sa.Column("id_preguntas_hijas", sa.String),
        schema="cpat",
    )

    tipo_respuesta = op.create_table(
        "tipo_respuesta",
        sa.Column("id_tipo_respuesta", sa.Integer, primary_key=True),
        sa.Column("tipo_opcion", sa.String, nullable=False),
        sa.Column("descripcion", sa.String, nullable=False),
        sa.Column("activo", sa.Boolean, nullable=False),
        sa.Column("fecha_creacion", sa.DateTime, nullable=False),
        sa.Column("fecha_actualizacion", sa.DateTime, nullable=False),
        schema="cpat",
    )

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

    data = load_data("sql_scripts/data/tipo_procedimiento.csv")
    data = correct_bool(data, "activo")
    op.bulk_insert(tipo_procedimiento, data)

    data = load_data("sql_scripts/data/preguntas.csv")
    data = correct_bool(data, "activo")
    data = normalize_null(data, ["id_institucion", "id_pregunta_padre"])
    op.bulk_insert(preguntas, data)

    data = load_data("sql_scripts/data/alternativas.csv")
    data = correct_bool(data, "carga_hijo")
    data = normalize_null(data, ["id_accion", "id_siguiente_pregunta"])
    data = normaliza_value_null(data)
    op.bulk_insert(alternativas, data)

    data = load_data("sql_scripts/data/tipo_respuesta.csv")
    data = correct_bool(data, "activo")
    data = normaliza_value_null(data)
    op.bulk_insert(tipo_respuesta, data)


def downgrade() -> None:
    op.drop_table("respuestas", schema="cpat")

    op.drop_table("tipo_respuesta", schema="cpat")

    op.drop_table("alternativas", schema="cpat")

    op.drop_table("preguntas", schema="cpat")

    op.drop_table("procedimiento_administrativo", schema="cpat")

    op.drop_table("tipo_procedimiento", schema="cpat")

    op.drop_table("acciones", schema="cpat")

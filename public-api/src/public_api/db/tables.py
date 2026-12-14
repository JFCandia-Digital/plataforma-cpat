"""Único lugar que conoce tablas, vistas y columnas de la base.

`sa.table` y `sa.column` describen solo lo que la API lee; no crean nada en la base.
"""

from typing import Any

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSON

preguntas = sa.table(
    "preguntas",
    sa.column("id_pregunta", sa.Integer),
    sa.column("pregunta", sa.String),
    sa.column("seccion", sa.String),
    sa.column("aplicacion", sa.String),
    sa.column("llave_api", sa.String),
    sa.column("descripcion_api", sa.Text),
    sa.column("secuencia", sa.Integer),
    sa.column("fecha_actualizacion", sa.DateTime),
    sa.column("tipo_respuesta_render", sa.String),
    schema="cpat",
)

alternativas = sa.table(
    "alternativas",
    sa.column("id_pregunta", sa.Integer),
    sa.column("id_alternativa", sa.Integer),
    sa.column("labels", sa.String),
    sa.column("descripcion_api", sa.Text),
    sa.column("orden_alternativa", sa.Integer),
    schema="cpat",
)

# Vista de la migración 0166 (0168 para `vigencia`): una fila por registro publicable. Las 11 columnas, en el orden
# de la vista (el test de deriva las compara con la base). Los objetos son `json`, no `jsonb`.
v_registros = sa.table(
    "v_registros",
    sa.column("id", sa.Integer),
    sa.column("codigo", sa.String),
    sa.column("tipo_procedimiento", JSON),
    sa.column("id_codificador", sa.BigInteger),
    sa.column("institucion", JSON),
    sa.column("nomina", JSON),
    sa.column("fecha_creacion", sa.Text),
    sa.column("fecha_actualizacion", sa.Text),
    sa.column("vigencia", sa.Text),
    sa.column("fecha_fin_vigencia", sa.Text),
    sa.column("estado", sa.String),
    schema="cpat",
)

# Las respuestas del formulario: los filtros de `nomina` buscan aquí (filtrar el json de la vista es mucho más lento).
respuestas = sa.table(
    "respuestas",
    sa.column("id_procedimiento", sa.Integer),
    sa.column("id_pregunta", sa.Integer),
    sa.column("id_alternativa", sa.Integer),
    schema="cpat",
)

# `tipo`, `vigente`, `sigla` y `ministerio_seguimiento` solo los lee /instituciones. `tipo` y `ministerio_seguimiento`
# son los mismos que usa la 0166 para armar `institucion` en v_registros; `sigla` viene de la 0047.
instituciones = sa.table(
    "instituciones",
    sa.column("id", sa.Integer),
    sa.column("codigo", sa.String),
    sa.column("descripcion", sa.String),
    sa.column("tipo", sa.String),
    sa.column("vigente", sa.Boolean),
    sa.column("sigla", sa.String),
    sa.column("ministerio_seguimiento", sa.String),
    sa.column("fecha_actualizacion", sa.DateTime),
    sa.column("updated_at", sa.DateTime),
    schema="cpat",
)

# Las cuatro siguientes solo se leen para el validador de caché de transacciones.
transacciones = sa.table(
    "transacciones",
    sa.column("anio", sa.Integer),
    sa.column("fecha_actualizacion", sa.DateTime),
    schema="cpat",
)

procedimiento_administrativo = sa.table(
    "procedimiento_administrativo",
    sa.column("fecha_actualizacion", sa.DateTime),
    schema="cpat",
)

periodos = sa.table(
    "periodos",
    sa.column("id", sa.Integer),
    sa.column("fecha_inicio", sa.DateTime),
    sa.column("fecha_fin", sa.DateTime),
    schema="cpat",
)

periodos_instituciones = sa.table(
    "periodos_instituciones",
    sa.column("periodo_id", sa.Integer),
    sa.column("oae_id", sa.Integer),
    sa.column("estado", sa.Integer),
    schema="cpat",
)

# Las 10 columnas de cpat.f_transacciones_api, en orden (versión de la 0173).
COLUMNAS_F_TRANSACCIONES_API: list[sa.ColumnClause[Any]] = [
    sa.column("institucion", JSON),
    sa.column("id", sa.Integer),
    sa.column("codigo", sa.String),
    sa.column("nombre", sa.Text),
    sa.column("canal", sa.String),
    sa.column("vigencia_canal", sa.String),
    sa.column("meses", JSON),
    sa.column("total", sa.BigInteger),
    sa.column("vigencia", sa.Text),
    sa.column("estado", sa.String),
]


def f_transacciones_api(
    anio: int,
    id_institucion: int,
    id_registro: int | None,
    codigo_registro: str | None,
) -> sa.TableValuedAlias:
    """`cpat.f_transacciones_api(...)` como si fuera una tabla, con los argumentos como bind params.

    Cada argumento va con su tipo (`CAST`): así un NULL llega tipado y Postgres encuentra la función.
    """
    return sa.func.cpat.f_transacciones_api(
        sa.cast(anio, sa.Integer),
        # _nivel_institucion: la función todavía lo acepta, pero la API consulta siempre por institución.
        sa.cast(None, sa.String),
        sa.cast(id_institucion, sa.Integer),
        sa.cast(id_registro, sa.Integer),
        sa.cast(codigo_registro, sa.String),
    ).table_valued(*COLUMNAS_F_TRANSACCIONES_API, name="t")

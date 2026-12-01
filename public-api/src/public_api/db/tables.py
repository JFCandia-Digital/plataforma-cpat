"""Único lugar que conoce tablas, vistas y columnas de la base.

`sa.table` y `sa.column` describen solo lo que la API lee; no crean nada en la base.
"""

from typing import Any

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

preguntas = sa.table(
    "preguntas",
    sa.column("id_pregunta", sa.Integer),
    sa.column("pregunta", sa.String),
    sa.column("seccion", sa.String),
    sa.column("aplicacion", sa.String),
    sa.column("llave_api", sa.String),
    sa.column("descripcion_api", sa.Text),
    sa.column("busqueda_api", sa.Boolean),
    sa.column("secuencia", sa.Integer),
    sa.column("fecha_actualizacion", sa.DateTime),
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

# Vista generada por cpat.f_generar_llaves_v_registros(). Las 50 columnas, en el orden de la vista
# (el test de deriva de la fase 4 las compara con la base).
v_registros = sa.table(
    "v_registros",
    sa.column("institucion", JSONB),
    sa.column("validado_autoridad", sa.String),
    sa.column("id", sa.Integer),
    sa.column("codigo", sa.String),
    sa.column("nombre", sa.Text),
    sa.column("tipo_procedimiento", JSONB),
    sa.column("soporte_electronico", sa.String),
    sa.column("descripcion", sa.Text),
    sa.column("area_responsable", sa.Text),
    sa.column("cargo_responsable", sa.Text),
    sa.column("tipo_inicio", sa.Text),
    sa.column("acto_inicio", sa.Text),
    sa.column("acto_termino", sa.Text),
    sa.column("producto_institucional", sa.Text),
    sa.column("numero_ley", sa.Text),
    sa.column("url_ley", sa.Text),
    sa.column("requiere_otras_fuentes", sa.Text),
    sa.column("otras_fuentes_normativas", JSONB),
    sa.column("pago_asociado", sa.Text),
    sa.column("tipo_usuario", sa.Text),
    sa.column("segmento_usuarios", sa.Text),
    sa.column("disponibilidad", sa.Text),
    sa.column("nivel_digitalizacion", sa.Text),
    sa.column("fecha_digitalizacion", sa.Text),
    sa.column("ingreso_solicitudes", sa.Text),
    sa.column("canales_transaccionales", JSONB),
    sa.column("tipo_expediente", sa.Text),
    sa.column("interesados_acceden_expediente", sa.Text),
    sa.column("caracteristicas_expediente", JSONB),
    sa.column("url_tramite", sa.Text),
    sa.column("url_ficha_chileatiende", sa.Text),
    sa.column("cantidad_plataformas", sa.Text),
    sa.column("alcance_plataformas", sa.Text),
    sa.column("origen_plataformas", JSONB),
    sa.column("autenticacion_usuarios", JSONB),
    sa.column("autenticacion_funcionarios", sa.Text),
    sa.column("firma_electronica", sa.Text),
    sa.column("practica_notificaciones", sa.Text),
    sa.column("etapas_notificacion", JSONB),
    sa.column("usa_notificador_estado", sa.Text),
    sa.column("requiere_documentos", sa.Text),
    sa.column("documentos_requeridos", JSONB),
    sa.column("requiere_documento_notarial", sa.Text),
    sa.column("documento_notarial_nombre", sa.Text),
    sa.column("medio_comunicaciones_oficiales", sa.Text),
    sa.column("fecha_creacion", sa.Text),
    sa.column("fecha_actualizacion", sa.Text),
    sa.column("vigencia", sa.Text),
    sa.column("fecha_fin_vigencia", sa.Text),
    sa.column("estado", sa.String),
    schema="cpat",
)

instituciones = sa.table(
    "instituciones",
    sa.column("id", sa.Integer),
    sa.column("codigo", sa.String),
    sa.column("descripcion", sa.String),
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

MESES = (
    "enero",
    "febrero",
    "marzo",
    "abril",
    "mayo",
    "junio",
    "julio",
    "agosto",
    "septiembre",
    "octubre",
    "noviembre",
    "diciembre",
)

# Los 37 atributos del tipo cpat.t_transacciones, en orden (versión de la 0153).
COLUMNAS_T_TRANSACCIONES: list[sa.ColumnClause[Any]] = [
    sa.column("codigo_institucion", sa.String),
    sa.column("nombre_institucion", sa.Text),
    sa.column("estado_registro", sa.Text),
    sa.column("validado_autoridad", sa.String),
    sa.column("validado_ctd", sa.String),
    sa.column("tipo_institucion", sa.String),
    sa.column("detalle_tipo_institucion", sa.String),
    sa.column("grupo_ltd", sa.String),
    sa.column("sigla", sa.String),
    sa.column("region", sa.String),
    sa.column("tipologia_subdere", sa.String),
    sa.column("id_registro", sa.Integer),
    sa.column("codigo_registro", sa.String),
    sa.column("nombre_registro", sa.Text),
    sa.column("vigencia_canal", sa.String),
    sa.column("canal_transaccional", sa.String),
    *(sa.column(mes, sa.String) for mes in MESES),
    sa.column("total", sa.String),
    sa.column("estado_transaccion_id", sa.Integer),
    sa.column("estado_transaccion", sa.Text),
    sa.column("clasificacion_bid", sa.String),
    sa.column("afecta_ltd", sa.String),
    sa.column("seguimiento_ltd", sa.Text),
    sa.column("nivel_institucion", sa.String),
    sa.column("ministerio", sa.Text),
    sa.column("codigo_ministerio", sa.String),
]


def f_transacciones(tipo_institucion: int, id_institucion: int, anio: int) -> sa.TableValuedAlias:
    """`cpat.f_transacciones(...)` como si fuera una tabla, con los argumentos como bind params."""
    return sa.func.cpat.f_transacciones(tipo_institucion, id_institucion, anio).table_valued(
        *COLUMNAS_T_TRANSACCIONES, name="t"
    )

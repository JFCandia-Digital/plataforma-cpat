"""0150_renombra llave_api de cpat.preguntas

Fija las 54 llave_api de cpat.preguntas con los nombres públicos de
cpat.v_registros. La vista (0151) y cpat.f_generar_llaves_v_registros() (0152)
toman de llave_api el nombre de cada columna y las llaves dentro de los grupos
JSON, así que esta revisión va antes que ellas.

Se actualiza por id_pregunta, sin importar el valor que tenga cada fila: en
cualquier ambiente las 54 quedan con el nombre final (31 cambian respecto de la
0146 y 23 conservan el mismo). Solo se escriben las filas que difieren. Varias
preguntas del grupo de documentos requeridos (43) comparten llave a propósito:
institucion_proveedora, documento y dato_solicitado.

Revision ID: a5fc66b9e550
Revises: 5c76d390a703
Create Date: 2026-11-19 17:01:09.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "a5fc66b9e550"
down_revision = "5c76d390a703"
branch_labels = None
depends_on = None

# (id_pregunta, llave_api de la 0146, llave_api nueva): las 54 preguntas con llave_api
RENOMBRES = [
    (4, "area_responsable", "area_responsable"),
    (5, "cargo_responsable", "cargo_responsable"),
    (6, "tipo_inicio", "tipo_inicio"),
    (8, "producto", "producto_institucional"),
    (9, "numero_ley", "numero_ley"),
    (10, "url_ley", "url_ley"),
    (11, "otras_fuentes", "otras_fuentes_normativas"),
    (12, "tipo_fuente_normativa", "tipo"),
    (13, "nombre_fuente_normativa", "nombre"),
    (15, "pago_asociado", "pago_asociado"),
    (16, "tipo_moneda", "tipo_moneda"),
    (17, "monto", "monto"),
    (18, "tipo_usuario", "tipo_usuario"),
    (19, "segmento_usuarios", "segmento_usuarios"),
    (23, "nivel_digitalizacion", "nivel_digitalizacion"),
    (24, "fecha_digitalizacion", "fecha_digitalizacion"),
    (27, "canales_transaccionales", "canales_transaccionales"),
    (28, "tipo_expediente", "tipo_expediente"),
    (29, "acceso_expediente", "interesados_acceden_expediente"),
    (30, "numero_plataformas_electronicas", "cantidad_plataformas"),
    (32, "alcance_plataformas_electronicas", "alcance_plataformas"),
    (33, "autenticacion", "autenticacion_usuarios"),
    (34, "firma_electronica", "firma_electronica"),
    (35, "notificaciones", "practica_notificaciones"),
    (42, "documentos_requeridos", "documentos_requeridos"),
    (43, "medio_obtencion", "interopera"),
    (59, "documento_notarial", "requiere_documento_notarial"),
    (60, "documento_notarial_nombre", "documento_notarial_nombre"),
    (62, "url_inicio", "url_tramite"),
    (63, "ficha_chileatiende", "ficha_chileatiende"),
    (65, "url_fuente_normativa", "url"),
    (68, "acto_inicio", "acto_inicio"),
    (69, "acto_termino", "acto_termino"),
    (72, "url_ficha_chileatiende", "url_ficha_chileatiende"),
    (84, "institucion_provee_solicitado_usuario", "institucion_proveedora"),
    (85, "documento_solicitado_usuario", "documento"),
    (86, "nombre_documento_solicitado_usuario", "documento"),
    (87, "institucion_provee_intercambio_manual", "institucion_proveedora"),
    (88, "tipo_informacion_intercambio_manual", "tipo_informacion"),
    (89, "documento_intercambio_manual", "documento"),
    (90, "nombre_documento_intercambio_manual", "documento"),
    (91, "medio_interoperabilidad", "via_interoperabilidad"),
    (92, "nombre_dato_intercambio_manual", "dato_solicitado"),
    (93, "institucion_provee_rie", "institucion_proveedora"),
    (94, "institucion_interopera", "institucion_proveedora"),
    (95, "servicio_web_rie", "servicio_web"),
    (97, "nombre_servicio_web_rie", "dato_solicitado"),
    (99, "nombre_dato_interopera", "dato_solicitado"),
    (100, "plataformas_digitalizacion", "origen_plataformas"),
    (101, "medio_comunicaciones_oficiales_oae", "medio_comunicaciones_oficiales"),
    (105, "disponibilidad", "disponibilidad"),
    (106, "autenticacion_funcionarios", "autenticacion_funcionarios"),
    (107, "inicio_solicitud", "ingreso_solicitudes"),
    (110, "expediente_electronico", "caracteristicas_expediente"),
]


def _renombrar(desde: int, hacia: int) -> None:
    valores = ",\n            ".join(f"({fila[0]}, '{fila[desde]}', '{fila[hacia]}')" for fila in RENOMBRES)
    op.execute(f"""
        UPDATE cpat.preguntas p
           SET llave_api = v.hacia
          FROM (VALUES
            {valores}
          ) AS v(id_pregunta, desde, hacia)
         WHERE p.id_pregunta = v.id_pregunta
           AND p.llave_api IS DISTINCT FROM v.hacia
    """)


def upgrade():
    _renombrar(desde=1, hacia=2)


def downgrade():
    _renombrar(desde=2, hacia=1)

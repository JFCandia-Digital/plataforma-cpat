"""0160_fija llave_api y busqueda_api de cpat.preguntas

Deja llave_api y busqueda_api de las 68 preguntas con los valores de la base
local al 2026-11-20 (54 con llave_api, 39 con busqueda_api en true). Con
la cadena completa no cambia nada: las 0150, 0155 y 0159 ya dejan estos valores. Sirve
para alinear un ambiente donde alguna pregunta se haya editado a mano.

Se actualiza por id_pregunta y solo se escriben las filas que difieren. Las preguntas
que no están en la lista no se tocan, y un id_pregunta que no existe en el ambiente no
hace nada.

No regenera cpat.v_registros: llave_api solo se usa cuando se ejecuta
cpat.f_generar_llaves_v_registros().

El downgrade no cambia nada: los valores anteriores dependen de cada ambiente, y en la
cadena completa son estos mismos.

Revision ID: afd7e58722c1
Revises: ffafc50cc6a4
Create Date: 2026-11-20 13:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "afd7e58722c1"
down_revision = "ffafc50cc6a4"
branch_labels = None
depends_on = None

# (id_pregunta, llave_api, busqueda_api)
PREGUNTAS = [
    (1, None, False),
    (2, None, False),
    (3, None, False),
    (4, "area_responsable", True),
    (5, "cargo_responsable", True),
    (6, "tipo_inicio", True),
    (8, "producto_institucional", True),
    (9, "numero_ley", True),
    (10, "url_ley", True),
    (11, "requiere_otras_fuentes", True),
    (12, "tipo", True),
    (13, "nombre", True),
    (15, "pago_asociado", True),
    (16, "tipo_moneda", True),
    (17, "monto", True),
    (18, "tipo_usuario", True),
    (19, "segmento_usuarios", True),
    (23, "nivel_digitalizacion", True),
    (24, "fecha_digitalizacion", True),
    (27, "canales_transaccionales", True),
    (28, "tipo_expediente", True),
    (29, "interesados_acceden_expediente", True),
    (30, "cantidad_plataformas", True),
    (32, "alcance_plataformas", True),
    (33, "autenticacion_usuarios", True),
    (34, "firma_electronica", True),
    (35, "practica_notificaciones", True),
    (36, None, False),
    (37, None, False),
    (42, "requiere_documentos", True),
    (43, "interopera", False),
    (59, "requiere_documento_notarial", True),
    (60, "documento_notarial_nombre", True),
    (61, None, False),
    (62, "url_tramite", True),
    (63, "ficha_chileatiende", True),
    (64, None, False),
    (65, "url", True),
    (68, "acto_inicio", True),
    (69, "acto_termino", True),
    (72, "url_ficha_chileatiende", True),
    (73, None, False),
    (74, None, False),
    (84, "institucion_proveedora", False),
    (85, "documento", False),
    (86, "documento", False),
    (87, "institucion_proveedora", False),
    (88, "tipo_informacion", False),
    (89, "documento", False),
    (90, "documento", False),
    (91, "via_interoperabilidad", False),
    (92, "dato_solicitado", False),
    (93, "institucion_proveedora", False),
    (94, "institucion_proveedora", False),
    (95, "servicio_web", False),
    (97, "dato_solicitado", False),
    (98, None, False),
    (99, "dato_solicitado", False),
    (100, "origen_plataformas", True),
    (101, "medio_comunicaciones_oficiales", True),
    (102, None, False),
    (103, None, False),
    (104, None, False),
    (105, "disponibilidad", True),
    (106, "autenticacion_funcionarios", True),
    (107, "ingreso_solicitudes", True),
    (109, None, False),
    (110, "caracteristicas_expediente", True),
]


def _valor(llave_api):
    return "NULL" if llave_api is None else f"'{llave_api}'"


def upgrade():
    valores = ",\n            ".join(
        f"({i}, {_valor(llave)}, {str(busqueda).lower()})" for i, llave, busqueda in PREGUNTAS
    )
    op.execute(f"""
        UPDATE cpat.preguntas p
           SET llave_api = v.llave_api,
               busqueda_api = v.busqueda_api
          FROM (VALUES
            {valores}
          ) AS v(id_pregunta, llave_api, busqueda_api)
         WHERE p.id_pregunta = v.id_pregunta
           AND (p.llave_api IS DISTINCT FROM v.llave_api OR p.busqueda_api IS DISTINCT FROM v.busqueda_api)
    """)


def downgrade():
    # Sin cambios: ver el docstring
    pass

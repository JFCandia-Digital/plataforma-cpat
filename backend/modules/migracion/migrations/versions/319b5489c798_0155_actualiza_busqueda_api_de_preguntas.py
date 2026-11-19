"""0155_actualiza busqueda_api de cpat.preguntas

Deja cpat.preguntas.busqueda_api con los valores definidos para la API pública:
39 preguntas en true (todas con llave_api) y 29 en false. Respecto del valor
inicial de la 0154 (true para las 54 con llave_api), pasan a false las 15
preguntas miembro del grupo de documentos requeridos (43).

Se actualiza por id_pregunta y solo se escriben las filas que difieren. Las
preguntas que no están en la lista no se tocan.

Revision ID: 319b5489c798
Revises: 839adb87d22b
Create Date: 2026-11-19 21:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "319b5489c798"
down_revision = "839adb87d22b"
branch_labels = None
depends_on = None

# (id_pregunta, busqueda_api)
BUSQUEDA_API = [
    (1, False),
    (2, False),
    (3, False),
    (4, True),  # area_responsable
    (5, True),  # cargo_responsable
    (6, True),  # tipo_inicio
    (8, True),  # producto_institucional
    (9, True),  # numero_ley
    (10, True),  # url_ley
    (11, True),  # otras_fuentes_normativas
    (12, True),  # tipo
    (13, True),  # nombre
    (15, True),  # pago_asociado
    (16, True),  # tipo_moneda
    (17, True),  # monto
    (18, True),  # tipo_usuario
    (19, True),  # segmento_usuarios
    (23, True),  # nivel_digitalizacion
    (24, True),  # fecha_digitalizacion
    (27, True),  # canales_transaccionales
    (28, True),  # tipo_expediente
    (29, True),  # interesados_acceden_expediente
    (30, True),  # cantidad_plataformas
    (32, True),  # alcance_plataformas
    (33, True),  # autenticacion_usuarios
    (34, True),  # firma_electronica
    (35, True),  # practica_notificaciones
    (36, False),
    (37, False),
    (42, True),  # documentos_requeridos
    (43, False),  # interopera
    (59, True),  # requiere_documento_notarial
    (60, True),  # documento_notarial_nombre
    (61, False),
    (62, True),  # url_tramite
    (63, True),  # ficha_chileatiende
    (64, False),
    (65, True),  # url
    (68, True),  # acto_inicio
    (69, True),  # acto_termino
    (72, True),  # url_ficha_chileatiende
    (73, False),
    (74, False),
    (84, False),  # institucion_proveedora
    (85, False),  # documento
    (86, False),  # documento
    (87, False),  # institucion_proveedora
    (88, False),  # tipo_informacion
    (89, False),  # documento
    (90, False),  # documento
    (91, False),  # via_interoperabilidad
    (92, False),  # dato_solicitado
    (93, False),  # institucion_proveedora
    (94, False),  # institucion_proveedora
    (95, False),  # servicio_web
    (97, False),  # dato_solicitado
    (98, False),
    (99, False),  # dato_solicitado
    (100, True),  # origen_plataformas
    (101, True),  # medio_comunicaciones_oficiales
    (102, False),
    (103, False),
    (104, False),
    (105, True),  # disponibilidad
    (106, True),  # autenticacion_funcionarios
    (107, True),  # ingreso_solicitudes
    (109, False),
    (110, True),  # caracteristicas_expediente
]


def upgrade():
    valores = ",\n            ".join(f"({i}, {str(v).lower()})" for i, v in BUSQUEDA_API)
    op.execute(f"""
        UPDATE cpat.preguntas p
           SET busqueda_api = v.busqueda_api
          FROM (VALUES
            {valores}
          ) AS v(id_pregunta, busqueda_api)
         WHERE p.id_pregunta = v.id_pregunta
           AND p.busqueda_api IS DISTINCT FROM v.busqueda_api
    """)


def downgrade():
    # Vuelve al valor inicial de la 0154: true para las preguntas con llave_api
    ids = ", ".join(str(i) for i, _ in BUSQUEDA_API)
    op.execute(f"""
        UPDATE cpat.preguntas
           SET busqueda_api = (llave_api IS NOT NULL)
         WHERE id_pregunta IN ({ids})
           AND busqueda_api IS DISTINCT FROM (llave_api IS NOT NULL)
    """)

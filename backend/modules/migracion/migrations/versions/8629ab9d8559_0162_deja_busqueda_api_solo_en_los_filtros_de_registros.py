"""0162_deja busqueda_api solo en los filtros de /registros

busqueda_api pasa a significar que la pregunta es un parámetro de búsqueda en
/cpat/v1/registros de la API pública (allí se publica como permite_busqueda,
Sí/No). Queda en true en las 11 preguntas que son filtro y en false en todas las
demás.

Los otros filtros de /registros (id, codigo, nombre, tipo, estado, vigencia y
usa_notificador_estado) son datos del registro, no preguntas, y la API los
define en su código. Las preguntas 12 (tipo) y 13 (nombre) son llaves dentro de
otras_fuentes_normativas, no el tipo y el nombre del registro, así que quedan
en false.

Se actualizan todas las filas de cpat.preguntas, y solo se escriben las que
difieren. El downgrade vuelve a los valores de la 0160 (39 en true) en las
preguntas de esa lista; las demás quedan en false.

Revision ID: 8629ab9d8559
Revises: 02c71a80873e
Create Date: 2026-11-20 17:00:00.000000

"""
import importlib.util
import os

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "8629ab9d8559"
down_revision = "02c71a80873e"
branch_labels = None
depends_on = None

# id_pregunta: llave_api de las preguntas que son filtro de /registros
FILTROS = {
    11: "requiere_otras_fuentes",
    15: "pago_asociado",
    18: "tipo_usuario",
    23: "nivel_digitalizacion",
    28: "tipo_expediente",
    29: "interesados_acceden_expediente",
    34: "firma_electronica",
    35: "practica_notificaciones",
    42: "requiere_documentos",
    101: "medio_comunicaciones_oficiales",
    107: "ingreso_solicitudes",
}


def _migracion(nombre: str):
    """Carga otra revisión de esta carpeta para reutilizar sus datos en el downgrade."""
    ruta = os.path.join(os.path.dirname(__file__), nombre)
    spec = importlib.util.spec_from_file_location(f"_cpat_migracion_{nombre[:12]}", ruta)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def upgrade():
    ids = ", ".join(str(i) for i in sorted(FILTROS))
    op.execute(f"""
        UPDATE cpat.preguntas
           SET busqueda_api = (id_pregunta IN ({ids}))
         WHERE busqueda_api IS DISTINCT FROM (id_pregunta IN ({ids}))
    """)


def downgrade():
    # Vuelve a los valores de busqueda_api de la 0160
    anteriores = _migracion("afd7e58722c1_0160_fija_llave_api_y_busqueda_api_de_preguntas.py").PREGUNTAS
    valores = ",\n            ".join(f"({i}, {str(b).lower()})" for i, _, b in anteriores)
    op.execute(f"""
        UPDATE cpat.preguntas p
           SET busqueda_api = v.busqueda_api
          FROM (VALUES
            {valores}
          ) AS v(id_pregunta, busqueda_api)
         WHERE p.id_pregunta = v.id_pregunta
           AND p.busqueda_api IS DISTINCT FROM v.busqueda_api
    """)

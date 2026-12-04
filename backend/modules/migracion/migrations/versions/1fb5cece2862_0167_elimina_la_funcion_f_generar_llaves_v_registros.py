"""0167_elimina la función cpat.f_generar_llaves_v_registros

Desde la 0166, cpat.v_registros ya no se arma con una columna por llave_api:
es una vista fija, con las respuestas agrupadas en nomina. La función
cpat.f_generar_llaves_v_registros() quedó sin uso, y si alguien la ejecutara
haría DROP + CREATE de cpat.v_registros con la estructura anterior, borrando
la vista nueva sin aviso. Por eso se elimina.

El downgrade vuelve a crear la función tal como quedó en la 0164, sin
ejecutarla: en la 0166 la vista es la nueva. El downgrade de la 0166 la usa
para regenerar la cpat.v_registros anterior.

Revision ID: 1fb5cece2862
Revises: f9b2535fd7d5
Create Date: 2026-12-03 00:00:00.000000

"""
import importlib.util
import os

from alembic import op


# revision identifiers, used by Alembic.
revision = "1fb5cece2862"
down_revision = "f9b2535fd7d5"
branch_labels = None
depends_on = None


def _migracion(nombre: str):
    """Carga otra revisión de esta carpeta para reutilizar su definición en el downgrade."""
    ruta = os.path.join(os.path.dirname(__file__), nombre)
    spec = importlib.util.spec_from_file_location(f"_cpat_migracion_{nombre[:12]}", ruta)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def upgrade():
    op.execute("DROP FUNCTION IF EXISTS cpat.f_generar_llaves_v_registros()")


def downgrade():
    # Solo la función de la 0164; la vista no se toca
    m0164 = _migracion("f2d83ce90c75_0164_actualiza_la_funcion_f_generar_llaves_v_registros.py")
    op.execute("DROP FUNCTION IF EXISTS cpat.f_generar_llaves_v_registros()")
    op.execute(m0164.FUNCION)

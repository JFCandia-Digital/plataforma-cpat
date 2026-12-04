"""0168_vigencia en snake_case en cpat.v_registros

La columna vigencia de cpat.v_registros pasa de Vigente / No Vigente a
vigente / no_vigente, para que los valores que se filtran en la API sigan la
misma regla que institucion.nivel (municipalidad / nivel_central) y que
vigencia_canal de cpat.f_transacciones_api (0169).

El resto de la vista queda igual que en la 0166. Se usa CREATE OR REPLACE VIEW
sin DROP: las columnas y sus tipos no cambian, así que se conserva el
GRANT SELECT a cpat_public_api.

El downgrade vuelve a la vista de la 0166, también con CREATE OR REPLACE.

Revision ID: 7def7216718e
Revises: 1fb5cece2862
Create Date: 2026-12-03 00:00:00.000000

"""
import importlib.util
import os

from alembic import op


# revision identifiers, used by Alembic.
revision = "7def7216718e"
down_revision = "1fb5cece2862"
branch_labels = None
depends_on = None

VIGENCIA_0166 = "THEN 'Vigente' ELSE 'No Vigente' END AS vigencia"
VIGENCIA_0168 = "THEN 'vigente' ELSE 'no_vigente' END AS vigencia"


def _migracion(nombre: str):
    """Carga otra revisión de esta carpeta para reutilizar su definición."""
    ruta = os.path.join(os.path.dirname(__file__), nombre)
    spec = importlib.util.spec_from_file_location(f"_cpat_migracion_{nombre[:12]}", ruta)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def _m0166():
    return _migracion("f9b2535fd7d5_0166_reemplaza_la_vista_cpat_v_registros.py")


def vista() -> str:
    """La vista de la 0166 con vigencia en snake_case. Falla si la expresión ya no está tal cual."""
    vista_0166 = _m0166().VISTA
    if vista_0166.count(VIGENCIA_0166) != 1:
        raise RuntimeError("0168: no se encontró la expresión de vigencia de la 0166 en cpat.v_registros")
    return vista_0166.replace(VIGENCIA_0166, VIGENCIA_0168)


def upgrade():
    op.execute(vista())


def downgrade():
    op.execute(_m0166().VISTA)

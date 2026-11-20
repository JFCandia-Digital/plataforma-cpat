"""0161_copia tooltip_descripcion a descripcion_api en cpat.preguntas

Llena descripcion_api con tooltip_descripcion en las preguntas que tienen
llave_api. Un tooltip vacío o solo con espacios queda como NULL, no como
texto vacío: así quien lea descripcion_api puede usar otro texto, por ejemplo
el de pregunta.

Copia el valor de cada ambiente. Solo escribe las filas que difieren y
reemplaza el descripcion_api que ya tuvieran: hasta ahora ninguna migración lo
llena (la 0146 lo agregó en NULL). Las preguntas sin llave_api no se tocan.

El downgrade vuelve a NULL solo las filas cuyo descripcion_api sigue siendo el
valor copiado; si después se editó a mano, se mantiene.

Revision ID: 02c71a80873e
Revises: afd7e58722c1
Create Date: 2026-11-20 15:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "02c71a80873e"
down_revision = "afd7e58722c1"
branch_labels = None
depends_on = None

TOOLTIP = "NULLIF(btrim(tooltip_descripcion), '')"


def upgrade():
    op.execute(f"""
        UPDATE cpat.preguntas
           SET descripcion_api = {TOOLTIP}
         WHERE llave_api IS NOT NULL
           AND descripcion_api IS DISTINCT FROM {TOOLTIP}
    """)


def downgrade():
    op.execute(f"""
        UPDATE cpat.preguntas
           SET descripcion_api = NULL
         WHERE llave_api IS NOT NULL
           AND descripcion_api IS NOT NULL
           AND descripcion_api = {TOOLTIP}
    """)

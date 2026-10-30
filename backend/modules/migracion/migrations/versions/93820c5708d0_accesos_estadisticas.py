"""accesos estadisticas

Da permiso de ver el módulo Estadísticas (modulos.id=11, url_path='statistics')
a todos los perfiles, ya que el front muestra la pantalla a todos y
check_permission ahora valida ese acceso.

Revision ID: 93820c5708d0
Revises: f8fcdc9d6523
Create Date: 2026-10-20 12:00:00.000000

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "93820c5708d0"
down_revision = "f8fcdc9d6523"
branch_labels = None
depends_on = None

MODULO_ESTADISTICAS = 11
PERFILES = (2, 3, 4, 5, 6, 7, 8)


def upgrade():
    for perfil_id in PERFILES:
        # Se omite si el perfil ya tiene fila para el módulo (el administrador ya la tenía).
        op.execute(f"""
            INSERT INTO cpat.accesos(perfil_id, modulo_id, ver)
            SELECT {perfil_id}, {MODULO_ESTADISTICAS}, true
            WHERE NOT EXISTS (
                SELECT 1 FROM cpat.accesos
                WHERE perfil_id = {perfil_id} AND modulo_id = {MODULO_ESTADISTICAS}
            );
        """)


def downgrade():
    # Se conserva la fila del administrador (perfil 1), que existía antes.
    op.execute(f"""
        DELETE FROM cpat.accesos
        WHERE modulo_id = {MODULO_ESTADISTICAS} AND perfil_id IN (2, 3, 4, 5, 6, 7, 8);
    """)

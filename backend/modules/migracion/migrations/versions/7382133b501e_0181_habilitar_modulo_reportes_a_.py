"""0181_habilitar_modulo_reportes_a_invitado_general

Habilita el módulo Reportes (modulos.id=6, url_path='reportes') para el perfil
Invitado General (perfiles.id=6): ver y descargar en true. Antes estaban en
false, así que no veía el menú y check_permission rechazaba GET /reports,
aunque tenía reportes asignados en reportes_perfiles (ver 0180).

Revision ID: 7382133b501e
Revises: 69e06f55a63b
Create Date: 2026-12-23 13:54:31.501229

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '7382133b501e'
down_revision = '69e06f55a63b'
branch_labels = None
depends_on = None

MODULO_REPORTES = 6
PERFIL_INVITADO_GENERAL = 6


def upgrade():
    # La fila ya existe con ver y descargar en false; si falta, se crea.
    op.execute(f"""
        INSERT INTO cpat.accesos(perfil_id, modulo_id, ver, descargar)
        VALUES ({PERFIL_INVITADO_GENERAL}, {MODULO_REPORTES}, true, true)
        ON CONFLICT (perfil_id, modulo_id)
        DO UPDATE SET ver = true, descargar = true;
    """)


def downgrade():
    # Vuelve a los valores que tenía antes de esta migración.
    op.execute(f"""
        UPDATE cpat.accesos
        SET ver = false, descargar = false
        WHERE perfil_id = {PERFIL_INVITADO_GENERAL} AND modulo_id = {MODULO_REPORTES};
    """)

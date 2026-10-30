"""quita accesos gestion

Elimina las filas de cpat.accesos del módulo Gestión (modulos.id=3) para
todos los perfiles excepto el administrador (perfil 1). Esas filas tenían
todos los permisos en false, así que el acceso efectivo no cambia.

Revision ID: 8e26bc3911e2
Revises: 93820c5708d0
Create Date: 2026-10-20 12:00:00.000000

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "8e26bc3911e2"
down_revision = "93820c5708d0"
branch_labels = None
depends_on = None


def upgrade():
    op.execute(""" DELETE FROM cpat.accesos a WHERE a.modulo_id = 3 AND a.perfil_id != 1; """)


def downgrade():
    op.execute("""
        INSERT INTO cpat.accesos
        (perfil_id, modulo_id, ver, agregar, editar, borrar, eliminar, validar_enviar, descargar)
        VALUES(2, 3, false, false, false, false, false, NULL, false);
        INSERT INTO cpat.accesos
        (perfil_id, modulo_id, ver, agregar, editar, borrar, eliminar, validar_enviar, descargar)
        VALUES(3, 3, false, false, false, false, false, NULL, false);
        INSERT INTO cpat.accesos
        (perfil_id, modulo_id, ver, agregar, editar, borrar, eliminar, validar_enviar, descargar)
        VALUES(4, 3, false, false, false, false, false, NULL, false);
        INSERT INTO cpat.accesos
        (perfil_id, modulo_id, ver, agregar, editar, borrar, eliminar, validar_enviar, descargar)
        VALUES(5, 3, false, false, false, false, false, NULL, false);
        INSERT INTO cpat.accesos
        (perfil_id, modulo_id, ver, agregar, editar, borrar, eliminar, validar_enviar, descargar)
        VALUES(6, 3, false, false, false, false, false, NULL, false);
        INSERT INTO cpat.accesos
        (perfil_id, modulo_id, ver, agregar, editar, borrar, eliminar, validar_enviar, descargar)
        VALUES(7, 3, false, false, false, false, false, NULL, false);
        INSERT INTO cpat.accesos
        (perfil_id, modulo_id, ver, agregar, editar, borrar, eliminar, validar_enviar, descargar)
        VALUES(8, 3, false, false, false, false, false, NULL, false);
    """)

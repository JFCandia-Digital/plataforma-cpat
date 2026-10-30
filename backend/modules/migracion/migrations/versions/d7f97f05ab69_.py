"""empty message

Revision ID: d7f97f05ab69
Revises: 2d089b777a82
Create Date: 2026-07-23 17:42:40.574751

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "d7f97f05ab69"
down_revision = "2d089b777a82"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
        CREATE OR REPLACE VIEW cpat.v_perfiles_permisos AS
        SELECT 
            a.perfil_id, p.nombre as perfil, p.etiqueta as etiqueta_perfil, p.restricciones,
            a.modulo_id, m.modulo, m.url_path,
            a.ver, a.agregar, a.editar, a.borrar, a.eliminar, a.validar_enviar, a.descargar
        FROM cpat.accesos a 
        JOIN cpat.modulos m on a.modulo_id = m.id  
        JOIN cpat.perfiles p on a.perfil_id = p.id;
     """)


def downgrade():
    pass

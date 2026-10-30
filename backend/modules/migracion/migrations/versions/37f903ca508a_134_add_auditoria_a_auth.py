"""134 add auditoria a auth

Revision ID: 37f903ca508a
Revises: 4b71793a2750
Create Date: 2023-12-11 14:17:03.777066

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "37f903ca508a"
down_revision = "4b71793a2750"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("insert into cpat.modulos (id, modulo, mostrar) values (10, 'Auditoría', false);")
    op.execute("insert into cpat.rutas (modulo_id, ruta, politicas) values(10, '/auditoria*', 'audit');")
    op.execute(
        "insert into cpat.accesos (perfil_id,modulo_id,ver,agregar,editar,borrar,eliminar,validar_enviar,descargar) values (1, 10, true,null,null,null,null,null,null);"
    )


def downgrade() -> None:
    op.execute("delete from cpat.accesos where perfil_id = 1 and modulo_id = 10;")
    op.execute("delete from cpat.rutas where modulo_id =10;")
    op.execute("delete from cpat.modulos where id = 10;")

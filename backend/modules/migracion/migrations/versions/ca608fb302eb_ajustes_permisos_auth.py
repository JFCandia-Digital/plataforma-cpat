"""ajustes_permisos_auth

Revision ID: ca608fb302eb
Revises: 0771c59c372b
Create Date: 2023-10-06 16:20:20.659332

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "ca608fb302eb"
down_revision = "0771c59c372b"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("insert into cpat.rutas (modulo_id, ruta, politicas) values (2, '/perfiles/*', 'team');")
    op.execute("insert into cpat.rutas (modulo_id, ruta, politicas) values (2, '/instituciones/', 'team');")
    op.execute("insert into cpat.rutas (modulo_id, ruta, politicas) values (2, '/usuarios*', 'team');")
    op.execute("update cpat.rutas set ruta = '/perfiles*' where ruta = '/perfiles/' and modulo_id =3 ;")


def downgrade() -> None:
    op.execute("delete from cpat.rutas where modulo_id = 2 and ruta = '/perfiles/*';")
    op.execute("delete from cpat.rutas where modulo_id = 2 and ruta = '/instituciones/';")
    op.execute("delete from cpat.rutas where modulo_id = 2 and ruta = '/usuarios*';")
    op.execute("update cpat.rutas set ruta = '/perfiles/' where ruta = '/perfiles/*' and modulo_id =3 ;")

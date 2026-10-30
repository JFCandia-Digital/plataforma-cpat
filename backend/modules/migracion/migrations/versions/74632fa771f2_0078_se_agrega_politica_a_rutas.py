"""0078 se agrega politica a rutas

Revision ID: 74632fa771f2
Revises: 96e050da545b
Create Date: 2023-09-12 15:09:22.140910

"""

from alembic import op
import sqlalchemy as sa
from utils import load_data_from_csv

# revision identifiers, used by Alembic.
revision = "74632fa771f2"
down_revision = "96e050da545b"
branch_labels = None
depends_on = None
target_schema = "cpat"


def upgrade() -> None:
    op.execute("update cpat.rutas set politicas = 'contents,home,management' where politicas = 'contents,home';")
    op.execute("update cpat.rutas set politicas = 'notifications,management' where politicas = 'home,notifications';")
    op.execute("update cpat.rutas set politicas = 'notifications,management' where politicas = 'notifications';")
    op.execute("update cpat.rutas set politicas = 'user,management' where politicas = 'user';")
    op.execute("update cpat.rutas set politicas = 'oae,management' where politicas = 'oae';")
    op.execute("update cpat.rutas set politicas = 'profile,management' where politicas = 'profile';")
    op.execute(
        "update cpat.rutas set politicas = 'periods,processes,management' where politicas = 'periods,processes';"
    )
    op.execute("update cpat.rutas set politicas = 'home,management' where ruta = '/estado-periodo';")

    op.execute("update cpat.rutas set modulo_id = 3 where politicas = 'upload';")

    op.execute("update cpat.rutas set politicas = 'upload,management' where politicas = 'upload';")


def downgrade() -> None:
    op.execute("delete from cpat.accesos;")
    op.execute("delete from cpat.rutas;")
    op.execute("delete from cpat.modulos;")
    op.execute("alter table cpat.modulos drop column politicas;")

    load_data_from_csv("sql_scripts/data/update_20230911/modulos.csv", "modulos", target_schema)
    load_data_from_csv("sql_scripts/data/update_20230911/rutas.csv", "rutas", target_schema)
    load_data_from_csv(
        "sql_scripts/data/update_20230911/accesos.csv",
        "accesos",
        target_schema,
        ["ver", "agregar", "editar", "borrar", "eliminar", "validar_enviar", "descargar"],
    )

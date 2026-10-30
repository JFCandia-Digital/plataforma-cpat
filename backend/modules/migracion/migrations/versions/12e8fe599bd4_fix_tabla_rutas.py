"""fix tabla rutas

Revision ID: 12e8fe599bd4
Revises: dd4e4beaa5f2
Create Date: 2023-09-28 20:56:11.340622

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "12e8fe599bd4"
down_revision = "dd4e4beaa5f2"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        "insert into cpat.rutas (modulo_id, ruta, politicas) values (5, '/transacciones/archivo*', 'transactions');"
    )
    op.execute(
        "insert into cpat.rutas (modulo_id, ruta, politicas) values (5, '/transacciones/datos*', 'transactions');"
    )
    op.execute(
        "insert into cpat.rutas (modulo_id, ruta, politicas) values (5, '/transacciones/estado*', 'transactions');"
    )
    op.execute(
        "insert into cpat.rutas (modulo_id, ruta, politicas) values (5, '/transacciones/filtro*', 'transactions');"
    )

    op.execute("update cpat.rutas set ruta='/instituciones*' where ruta = '/instituciones';")
    op.execute("update cpat.rutas set ruta='/perfiles*' where ruta = '/perfiles';")

    op.execute("update cpat.rutas set ruta='/contenidos/documentos' where ruta='contenidos/documentos';")
    op.execute(
        "update cpat.rutas set ruta='/contenidos/documentos/upload_file_url' where ruta='contenidos/documentos/upload_file_url';"
    )
    op.execute("update cpat.rutas set ruta='/contenidos/ayuda*' where ruta='contenidos/ayuda';")
    op.execute(
        "update cpat.rutas set ruta='/contenidos/notificaciones_automaticas' where ruta='contenidos/notificaciones_automaticas';"
    )
    op.execute(
        "update cpat.rutas set ruta='/contenidos/documentos/download_file_url' where ruta='contenidos/documentos/download_file_url';"
    )

    op.execute("delete from cpat.rutas where ruta = '/contenidos*';")

    op.execute(
        "insert into cpat.rutas (modulo_id, ruta, politicas) values (4, '/caracterizacion/<oae_id>*', 'version');"
    )
    op.execute(
        "update cpat.rutas set ruta = '/caracterizacion/formulario*' where ruta = '/caracterizacion/formulario';"
    )


def downgrade() -> None:
    op.execute("delete from cpat.rutas where modulo_id = 5 and ruta='/transacciones/archivo*';")
    op.execute("delete from cpat.rutas where modulo_id = 5 and ruta='/transacciones/datos*';")
    op.execute("delete from cpat.rutas where modulo_id = 5 and ruta='/transacciones/estado*';")
    op.execute("delete from cpat.rutas where modulo_id = 5 and ruta='/transacciones/filtro*';")

    op.execute("update cpat.rutas set ruta='/instituciones' where ruta = '/instituciones*';")
    op.execute("update cpat.rutas set ruta='/perfiles/' where ruta = '/perfiles*';")

    op.execute("update cpat.rutas set ruta='contenidos/documentos' where ruta='/contenidos/documentos';")
    op.execute(
        "update cpat.rutas set ruta='contenidos/documentos/upload_file_url' where ruta='/contenidos/documentos/upload_file_url';"
    )
    op.execute("update cpat.rutas set ruta='contenidos/ayuda' where ruta='/contenidos/ayuda';")
    op.execute(
        "update cpat.rutas set ruta='contenidos/notificaciones_automaticas' where ruta='/contenidos/notificaciones_automaticas';"
    )
    op.execute(
        "update cpat.rutas set ruta='contenidos/documentos/download_file_url' where ruta='/contenidos/documentos/download_file_url';"
    )
    op.execute(
        "insert into cpat.rutas (modulo_id, ruta, politicas) values (3, '/contenidos*', 'contents,home,management');"
    )

    op.execute("delete from cpat.rutas where modulo_id = 4 and ruta='/caracterizacion/<oae_id>*';")
    op.execute(
        "update cpat.rutas set ruta = '/caracterizacion/formulario' where ruta = '/caracterizacion/formulario*';"
    )

"""fix permisos transacciones

Revision ID: ffd720ec2eb5
Revises: f73d17ba4ac4
Create Date: 2023-10-02 18:13:55.568868

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "ffd720ec2eb5"
down_revision = "f73d17ba4ac4"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("insert into cpat.rutas(modulo_id, ruta, politicas) values (5, '/transacciones/api*', 'transactions');")
    op.execute(
        "update cpat.rutas set ruta = '/transacciones/descargas*' where ruta = '/transacciones/descargas/template_transaccion/<oae_id>';"
    )
    op.execute("delete from cpat.rutas where modulo_id = 5 and ruta = '/transacciones/*/<oae_id>';")
    op.execute("update cpat.rutas set ruta = '/transacciones/uploadurl*' where ruta = '/transacciones/uploadurl';")
    op.execute("update cpat.rutas set ruta = '/transacciones/validacion*' where ruta = '/transacciones/validacion';")


def downgrade() -> None:
    op.execute("delete from cpat.rutas where modulo_id = 5 and ruta = '/transacciones/api*';")
    op.execute(
        "insert into cpat.rutas(modulo_id, ruta, politicas) values (5, '/transacciones/*/<oae_id>', 'transactions');"
    )
    op.execute(
        "update cpat.rutas set ruta = '/transacciones/descargas/template_transaccion/<oae_id>' where ruta = '/transacciones/descargas*';"
    )
    op.execute("update cpat.rutas set ruta = '/transacciones/uploadurl' where ruta = '/transacciones/uploadurl*';")
    op.execute("update cpat.rutas set ruta = '/transacciones/validacion' where ruta = '/transacciones/validacion*';")

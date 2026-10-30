"""nueva ruta caracterizacion

Revision ID: 4589af875904
Revises: d80f0717ebc0
Create Date: 2023-10-10 23:12:23.008717

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "4589af875904"
down_revision = "d80f0717ebc0"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("insert into cpat.rutas values (4, '/caracterizacion/<oae_id>', 'version');")
    op.execute("insert into cpat.rutas values (4, '/caracterizacion/filtro-pa', 'version');")


def downgrade() -> None:
    op.execute("delete from cpat.rutas where ruta = '/caracterizacion/<oae_id>' and modulo_id =4;")
    op.execute("delete from cpat.rutas where ruta = '/caracterizacion/filtro-pa' and modulo_id =4;")

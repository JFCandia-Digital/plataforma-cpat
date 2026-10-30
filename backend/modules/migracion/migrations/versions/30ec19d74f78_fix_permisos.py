"""fix permisos

Revision ID: 30ec19d74f78
Revises: 12e8fe599bd4
Create Date: 2023-10-02 15:09:55.939771

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "30ec19d74f78"
down_revision = "12e8fe599bd4"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("update cpat.rutas set ruta ='/periodos*' where ruta = '/periodos';")
    op.execute("update cpat.rutas set ruta ='/change*' where ruta = 'change';")


def downgrade() -> None:
    op.execute("update cpat.rutas set ruta ='/periodos' where ruta = '/periodos*' and modulo_id=3; ")
    op.execute("update cpat.rutas set ruta ='change' where ruta = '/change*';")

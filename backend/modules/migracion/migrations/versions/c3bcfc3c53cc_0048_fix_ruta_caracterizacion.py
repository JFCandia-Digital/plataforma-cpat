"""0048 fix ruta caracterizacion

Revision ID: c3bcfc3c53cc
Revises: 5572d913e3ed
Create Date: 2023-08-10 13:01:19.730116

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "c3bcfc3c53cc"
down_revision = "5572d913e3ed"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""update cpat.rutas set ruta = '/integracion/data*' where id = 133;""")


def downgrade() -> None:
    pass

"""0038_fix_permisos_periodos

Revision ID: 265667d335b4
Revises: 38866943bd80
Create Date: 2023-08-01 11:58:51.053944

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "265667d335b4"
down_revision = "38866943bd80"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """UPDATE cpat.rutas SET dominio='periodos', ruta='/periodos*', politicas='periods,processes' WHERE id = 17;"""
    )


def downgrade() -> None:
    op.execute(
        """UPDATE cpat.rutas SET dominio='periodos	/periodos*', ruta='periods', politicas='processes' WHERE id = 17;"""
    )

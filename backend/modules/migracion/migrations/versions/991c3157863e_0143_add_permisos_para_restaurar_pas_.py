"""0143 add permisos para restaurar PAs para admin

Revision ID: 991c3157863e
Revises: 10cef218f6da
Create Date: 2024-02-19 17:44:13.804182

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "991c3157863e"
down_revision = "10cef218f6da"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        INSERT INTO cpat.rutas (modulo_id,ruta,politicas) VALUES
        (4,'/caracterizacion/change_pa_status','version');
        """
    )


def downgrade() -> None:
    op.execute(
        """
        DELETE FROM cpat.rutas WHERE ruta = '/caracterizacion/change_pa_status';
        """
    )

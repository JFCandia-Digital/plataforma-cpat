"""0117 update politicas para reportes

Revision ID: 41a4cc975625
Revises: 659ab2d9f5ac
Create Date: 2023-11-09 19:13:24.610762

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "41a4cc975625"
down_revision = "659ab2d9f5ac"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # VOLVER ATRAS
    op.execute(
        """
        update cpat.rutas set politicas = 'home,reports' where modulo_id =1 and ruta='/reports*';
        """
    )
    # ALEMBIC
    op.execute(
        """
        update cpat.rutas set politicas = 'home' where modulo_id =1 and ruta='/reports*';
        """
    )


def downgrade() -> None:
    pass

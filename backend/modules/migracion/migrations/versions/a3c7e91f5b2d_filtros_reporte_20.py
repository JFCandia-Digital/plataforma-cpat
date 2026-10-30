"""filtros reporte 20

Agrega filtros de tipo de reporte y fecha al reporte id 20.

Revision ID: a3c7e91f5b2d
Revises: 821009446dc8
Create Date: 2026-10-26 12:00:00.000000

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "a3c7e91f5b2d"
down_revision = "821009446dc8"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        UPDATE cpat.reportes
        SET filtros = '{"Seleccione tipo de reporte":{"options":["Municipalidad","Nivel central"],"required": true},"Fecha":{"options":[],"required": true}}'::jsonb
        WHERE id = 20;
        """
    )


def downgrade() -> None:
    # El valor previo de filtros para el reporte 20 no está registrado en migraciones anteriores.
    pass

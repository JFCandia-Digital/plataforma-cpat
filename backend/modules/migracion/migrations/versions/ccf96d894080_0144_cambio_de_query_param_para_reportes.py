"""0144 cambio de query param para reportes

Revision ID: ccf96d894080
Revises: 991c3157863e
Create Date: 2024-02-20 09:49:06.926553

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "ccf96d894080"
down_revision = "991c3157863e"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        UPDATE cpat.reportes SET filtros='{"Año": {"options": [], "required": true}, "Seleccione tipo de reporte": {"options": ["Municipalidad","Nivel central"], "required": false}}'::json WHERE id=7;
        UPDATE cpat.reportes SET filtros='{"Año": {"options": [], "required": true}, "Seleccione tipo de reporte": {"options": ["Municipalidad","Nivel central"], "required": false}}'::json WHERE id=8;
        UPDATE cpat.reportes SET filtros='{"Seleccione tipo de reporte": {"options": ["Municipalidad","Nivel central"], "required": true}}'::json WHERE id=6;
        """
    )


def downgrade() -> None:
    op.execute(
        """
        UPDATE cpat.reportes SET filtros='{"Año": {"options": [], "required": true}, "Seleccione tipo de reporte": {"options": ["Municipios","Nivel central"], "required": false}}'::json WHERE id=7;
        UPDATE cpat.reportes SET filtros='{"Año": {"options": [], "required": true}, "Seleccione tipo de reporte": {"options": ["Municipios","Nivel central"], "required": false}}'::json WHERE id=8;
        UPDATE cpat.reportes SET filtros='{"Seleccione tipo de reporte": {"options": ["Municipios","Nivel central"], "required": true}}'::json WHERE id=6;
        """
    )

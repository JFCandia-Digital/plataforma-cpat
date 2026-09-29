"""0128 hotfix actualizar fuente en pregunta de interop

Revision ID: f7418108c503
Revises: 597ea5c8d89f
Create Date: 2023-11-29 12:03:34.355363

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'f7418108c503'
down_revision = '597ea5c8d89f'
branch_labels = None
depends_on = None


# /*
#  * Corregir filtro de instituciones para pregunta de datos, documentos y/o expediente para la opción 
#  * “no hay interoperabilidad, se intercambia manualmente con la institución, el filtro de instituciones
#  *  debe mostrar todo el listado de instituciones al igual que en el flujo de “no hay interoperabilidad 
#  *  se solicita a los usuarios”.
#  */

def upgrade() -> None:
    op.execute(
        """
        update cpat.preguntas set acciones = '{"integracion": {"id_integracion": 1,"path": "/v1/integracion/data/instituciones"}}'
        where id_pregunta = 87;
        """
    )


def downgrade() -> None:
    op.execute(
        """
        update cpat.preguntas set acciones = '{"integracion": {"id_integracion": 1,"path": "/v1/integracion/data/certificados"}}'
        where id_pregunta = 87;
        """
    )

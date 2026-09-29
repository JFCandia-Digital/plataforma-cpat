"""0128 actualizar fuente en pregunta de interop

Revision ID: b9a29e03dca6
Revises: df53cc9900e2
Create Date: 2023-11-29 10:18:29.540329

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'b9a29e03dca6'
down_revision = 'df53cc9900e2'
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

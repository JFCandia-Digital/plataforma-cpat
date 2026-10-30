"""0122 se elimina una alternativa

Revision ID: 8a4454f346b5
Revises: 2636ce38c5f5
Create Date: 2023-11-16 14:18:51.926005

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "8a4454f346b5"
down_revision = "2636ce38c5f5"
branch_labels = None
depends_on = None


# Pedido Antonio 16 noviembre 2023
# Eliminar alternativa  “utiliza más de un mecanismo de autenticación” de la pregunta “mecanismo de autenticación


def upgrade() -> None:
    # Delete answers that use this alternative
    op.execute(
        """
        delete from cpat.respuestas 
        where respuestas.id_alternativa = 121
        """
    )

    # Delete alternative
    op.execute(
        """
        delete from cpat.alternativas 
        where id_alternativa = 121; 
        """
    )


def downgrade() -> None:

    # Add alternative
    op.execute(
        """
        INSERT INTO cpat.alternativas
        (id_pregunta, labels, institucion, carga_hijo, id_siguiente_pregunta, descripcion, id_preguntas_hijas, acciones, valor_defecto, orden_alternativa)
        VALUES(33, 'Utiliza más de un mecanismo de autenticación.', '', false, NULL, 'Clave tributaria y/o claveúnica y/o un mecanismo propio.', '[]', '', '', 5);
        """
    )

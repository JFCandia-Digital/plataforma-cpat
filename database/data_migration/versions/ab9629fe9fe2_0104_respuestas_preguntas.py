"""0104 respuestas preguntas

Revision ID: ab9629fe9fe2
Revises: 31eef40e0d5d
Create Date: 2023-10-17 18:28:44.424560

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'ab9629fe9fe2'
down_revision = '31eef40e0d5d'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Eliminar columna 'cpat.codigo_procedimiento' de la tabla respuestas 
    op.drop_column('respuestas', 'codigo_procedimiento', schema='cpat')

    # Rellenar campo 'tooltip_descripcion' de la tabla preguntas con un lorem ipsum mediano
    op.execute("""
    UPDATE cpat.preguntas 
    SET tooltip_descripcion = 'Lorem ipsum dolor sit amet, consectetur adipiscing elit. Sed eget nibh auctor, tincidunt risus vitae, congue arcu. Nulla facilisi.'
    WHERE id_pregunta is not null
    """)



def downgrade() -> None:
    pass

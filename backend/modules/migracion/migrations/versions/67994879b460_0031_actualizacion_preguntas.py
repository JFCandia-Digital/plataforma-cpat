"""0031 actualizacion preguntas

Revision ID: 67994879b460
Revises: 1976b6bff300
Create Date: 2023-07-25 11:14:41.842814

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "67994879b460"
down_revision = "1976b6bff300"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("update cpat.preguntas set id_pregunta_padre = 0 where id_pregunta in (68,69) ")
    # Para modificar el mecanismo de autenticación.
    op.execute("update cpat.preguntas set id_pregunta_padre = 23 where id_pregunta = 33")
    op.execute("update cpat.alternativas set id_preguntas_hijas = '[33,24,25,26]' where id_alternativa = 23")
    op.execute("update cpat.alternativas set id_preguntas_hijas = '[33,24,26]' where id_alternativa = 23")

    op.execute(
        'update cpat.alternativas set acciones = \'{ "show" : { "alternativas" :  [99,96,101] }}\' where id_alternativa in (83,84,85,86)'
    )
    op.execute(
        'update cpat.alternativas set acciones = \'{ "show" : { "alternativas" :  [99,96,101,98] }}\' where id_alternativa in (87,88)'
    )


def downgrade() -> None:
    op.execute("update cpat.preguntas set id_pregunta_padre = 0 where id_pregunta in (68,69) ")

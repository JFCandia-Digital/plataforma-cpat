"""0126 cambio tipo de render pregunta id 17

Revision ID: 597ea5c8d89f
Revises: c383b78c8aea
Create Date: 2023-11-23 18:04:03.599386

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "597ea5c8d89f"
down_revision = "c383b78c8aea"
branch_labels = None
depends_on = None


# Para que se rendericen los decimales de los valores de dinero en la pregunta 17


def upgrade() -> None:
    op.execute(
        """
        update cpat.preguntas set tipo_respuesta_render = 'decimal'
        where id_pregunta = 17;
        """
    )


def downgrade() -> None:
    op.execute(
        """
        update cpat.preguntas set tipo_respuesta_render = 'number'
        where id_pregunta = 17;
        """
    )

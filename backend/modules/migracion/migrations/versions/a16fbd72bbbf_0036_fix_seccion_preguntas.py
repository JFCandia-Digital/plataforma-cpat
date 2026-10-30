"""0036 fix seccion preguntas

Revision ID: a16fbd72bbbf
Revises: cc5df9f838a5
Create Date: 2023-07-31 13:39:29.920908

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "a16fbd72bbbf"
down_revision = "cc5df9f838a5"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
               update cpat.preguntas 
               set seccion = 'notificaciones', 
               tipo_respuesta_render = 'radio-button' 
               where id_pregunta in (73,74)
               """)


def downgrade() -> None:
    pass

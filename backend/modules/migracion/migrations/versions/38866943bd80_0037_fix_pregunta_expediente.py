"""0037 fix pregunta expediente

Revision ID: 38866943bd80
Revises: a16fbd72bbbf
Create Date: 2023-07-31 15:57:12.074603

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "38866943bd80"
down_revision = "a16fbd72bbbf"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
               update cpat.alternativas 
               set carga_hijo = true, 
               id_siguiente_pregunta = 29,
               id_preguntas_hijas = '[29]'
               where id_alternativa = 200
               """)


def downgrade() -> None:
    pass

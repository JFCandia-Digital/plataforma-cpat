"""0127 cambio preguntas carga masiva

Revision ID: 8714cc339da2
Revises: 597ea5c8d89f
Create Date: 2023-11-24 19:16:23.473590

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "8714cc339da2"
down_revision = "597ea5c8d89f"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("update cpat.preguntas set carga_masiva = true where id_pregunta = 105;")
    op.execute("update cpat.preguntas set carga_masiva = false where id_pregunta =71;")


def downgrade() -> None:
    op.execute("update cpat.preguntas set carga_masiva = true where id_pregunta = 105;")
    op.execute("update cpat.preguntas set carga_masiva = false where id_pregunta =71;")

"""0101 preguntas y alternativas

Revision ID: 69409ef4bc17
Revises: 16863fb3a68a
Create Date: 2023-10-16 10:09:15.156069

"""

from alembic import op
import sqlalchemy as sa
from utils import upsert_from


# revision identifiers, used by Alembic.
revision = "69409ef4bc17"
down_revision = "16863fb3a68a"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """
    Se eliminan todas las referencias de las tablas alternativas y preguntas
    para cargar nuevamente con los valores actualizados
    """
    # delete rows from cpat.respuestas
    op.execute("DELETE FROM cpat.respuestas where id_pregunta is not null")

    # delete rows from cpat.alternativas
    op.execute("DELETE FROM cpat.alternativas where id_alternativa is not null")

    # delete rows from cpat.preguntas_deshabilitadas
    op.execute("DELETE FROM cpat.preguntas_deshabilitadas where pregunta_id is not null")

    # delete rows from cpat.preguntas
    op.execute("DELETE FROM cpat.preguntas where id_pregunta is not null")

    # Add preguntas
    upsert_from("sql_scripts/data/update_20231012/preguntas.csv", "preguntas", "cpat", "id_pregunta", ["grupo_id"])

    # Add alternativas
    upsert_from(
        "sql_scripts/data/update_20231012/alternativas.csv",
        "alternativas",
        "cpat",
        "id_alternativa",
        fill_null_cols=["id_siguiente_pregunta", "carga_hijo"],
    )


def downgrade() -> None:
    pass

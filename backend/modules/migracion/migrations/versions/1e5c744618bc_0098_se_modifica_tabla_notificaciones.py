"""0098 se modifica tabla notificaciones

Revision ID: 1e5c744618bc
Revises: 9f0156e27f00
Create Date: 2023-10-12 16:10:13.762854

"""

from alembic import op
import sqlalchemy as sa
from utils import upsert_from


# revision identifiers, used by Alembic.
revision = "1e5c744618bc"
down_revision = "9f0156e27f00"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # preguntas
    upsert_from("sql_scripts/data/update_20231012/preguntas.csv", "preguntas", "cpat", "id_pregunta", ["grupo_id"])

    # alternativas
    upsert_from(
        "sql_scripts/data/update_20231012/alternativas.csv",
        "alternativas",
        "cpat",
        "id_alternativa",
        fill_null_cols=["id_siguiente_pregunta", "carga_hijo"],
    )


def downgrade() -> None:
    pass

"""0089 update alternativas y preguntas

Revision ID: 76345dd5f972
Revises: 1dd7cdd6cbe7
Create Date: 2023-10-03 14:40:44.812801

"""

from alembic import op
import sqlalchemy as sa
from utils import upsert_from


# revision identifiers, used by Alembic.
revision = "76345dd5f972"
down_revision = "1dd7cdd6cbe7"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # preguntas
    upsert_from("sql_scripts/data/update_20231003/preguntas.csv", "preguntas", "cpat", "id_pregunta", ["grupo_id"])

    # alternativas
    upsert_from(
        "sql_scripts/data/update_20231003/alternativas.csv",
        "alternativas",
        "cpat",
        "id_alternativa",
        fill_null_cols=["id_siguiente_pregunta", "carga_hijo"],
    )


def downgrade() -> None:
    pass

"""0095 se modifican preguntas y alternativas

Revision ID: 099c58df9a75
Revises: 4589af875904
Create Date: 2023-10-10 23:24:27.843656

"""

from alembic import op
import sqlalchemy as sa
from utils import upsert_from


# revision identifiers, used by Alembic.
revision = "099c58df9a75"
down_revision = "4589af875904"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # preguntas
    upsert_from("sql_scripts/data/update_20231010/preguntas.csv", "preguntas", "cpat", "id_pregunta", ["grupo_id"])

    # alternativas
    upsert_from(
        "sql_scripts/data/update_20231010/alternativas.csv",
        "alternativas",
        "cpat",
        "id_alternativa",
        fill_null_cols=["id_siguiente_pregunta", "carga_hijo"],
    )


def downgrade() -> None:
    pass

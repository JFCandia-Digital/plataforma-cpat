"""0092 se modifican preguntas y alternativas

Revision ID: 02ac1467ba50
Revises: 66bbbb6542b8
Create Date: 2023-10-08 19:21:10.650148

"""

from alembic import op
import sqlalchemy as sa
from utils import upsert_from


# revision identifiers, used by Alembic.
revision = "02ac1467ba50"
down_revision = "66bbbb6542b8"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # preguntas
    upsert_from("sql_scripts/data/update_20231008/preguntas.csv", "preguntas", "cpat", "id_pregunta", ["grupo_id"])

    # alternativas
    upsert_from(
        "sql_scripts/data/update_20231008/alternativas.csv",
        "alternativas",
        "cpat",
        "id_alternativa",
        fill_null_cols=["id_siguiente_pregunta", "carga_hijo"],
    )


def downgrade() -> None:
    pass

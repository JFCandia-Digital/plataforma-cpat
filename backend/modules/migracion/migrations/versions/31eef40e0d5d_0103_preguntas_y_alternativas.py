"""0103 preguntas y alternativas

Revision ID: 31eef40e0d5d
Revises: 955f226b059b
Create Date: 2023-10-17 14:40:19.881443

"""

from alembic import op
import sqlalchemy as sa
from utils import upsert_from


# revision identifiers, used by Alembic.
revision = "31eef40e0d5d"
down_revision = "955f226b059b"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # preguntas
    upsert_from("sql_scripts/data/update_20231017/preguntas.csv", "preguntas", "cpat", "id_pregunta", ["grupo_id"])

    # alternativas
    upsert_from(
        "sql_scripts/data/update_20231017/alternativas.csv",
        "alternativas",
        "cpat",
        "id_alternativa",
        fill_null_cols=["id_siguiente_pregunta", "carga_hijo"],
    )


def downgrade() -> None:
    pass

"""0106 respuestas preguntas

Revision ID: edf65c3247ac
Revises: 06d755205a30
Create Date: 2023-10-23 17:25:23.506120

"""

from alembic import op
import sqlalchemy as sa
from utils import upsert_from


# revision identifiers, used by Alembic.
revision = "edf65c3247ac"
down_revision = "06d755205a30"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """
    VERSION BASADA EN LAS REVISIONES: https://docs.google.com/spreadsheets/d/1VCyQi19Qql2K5WYGHuFJVpm1LWIlR2CBhgtRNZTC5DY/edit?usp=sharing
    """
    # preguntas
    upsert_from("sql_scripts/data/update_20231023_v2/preguntas.csv", "preguntas", "cpat", "id_pregunta", ["grupo_id"])

    # alternativas
    upsert_from(
        "sql_scripts/data/update_20231023_v2/alternativas.csv",
        "alternativas",
        "cpat",
        "id_alternativa",
        fill_null_cols=["id_siguiente_pregunta", "carga_hijo"],
    )


def downgrade() -> None:
    pass

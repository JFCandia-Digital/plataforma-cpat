"""0050 update preguntas otros

Revision ID: ac9b51a89058
Revises: 525a1841fd97
Create Date: 2023-08-11 16:02:36.926688

"""

from alembic import op
import sqlalchemy as sa
from utils import upsert_from


# revision identifiers, used by Alembic.
revision = "ac9b51a89058"
down_revision = "525a1841fd97"
branch_labels = None
depends_on = None

target_schema = "cpat"


def upgrade() -> None:
    upsert_from("sql_scripts/data/update_20230811/preguntas.csv", "preguntas", target_schema, "id_pregunta")
    upsert_from(
        "sql_scripts/data/update_20230811/alternativas.csv",
        "alternativas",
        target_schema,
        "id_alternativa",
        fill_null_cols=["id_siguiente_pregunta", "carga_hijo"],
    )


def downgrade() -> None:
    pass

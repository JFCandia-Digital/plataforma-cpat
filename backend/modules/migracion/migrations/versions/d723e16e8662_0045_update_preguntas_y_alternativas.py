"""0045 update preguntas y alternativas

Revision ID: d723e16e8662
Revises: 8887804afbad
Create Date: 2023-08-08 14:58:10.387875

"""

from alembic import op
import sqlalchemy as sa
from utils import upsert_from

# revision identifiers, used by Alembic.
revision = "d723e16e8662"
down_revision = "8887804afbad"
branch_labels = None
depends_on = None

target_schema = "cpat"


def upgrade() -> None:
    upsert_from("sql_scripts/data/update_20230808/preguntas.csv", "preguntas", target_schema, "id_pregunta")
    upsert_from(
        "sql_scripts/data/update_20230808/alternativas.csv",
        "alternativas",
        target_schema,
        "id_alternativa",
        fill_null_cols=["id_siguiente_pregunta", "carga_hijo"],
    )


def downgrade() -> None:
    pass

"""0065 update preguntas 08-31

Revision ID: f6b0d9a3404e
Revises: 08acd51678cc
Create Date: 2023-08-31 16:16:32.011744

"""

from alembic import op
import sqlalchemy as sa
from utils import upsert_from

# revision identifiers, used by Alembic.
revision = "f6b0d9a3404e"
down_revision = "08acd51678cc"
branch_labels = None
depends_on = None

target_schema = "cpat"


def upgrade() -> None:
    upsert_from("sql_scripts/data/update_20230831/preguntas.csv", "preguntas", target_schema, "id_pregunta")
    upsert_from(
        "sql_scripts/data/update_20230831/alternativas.csv",
        "alternativas",
        target_schema,
        "id_alternativa",
        fill_null_cols=["id_siguiente_pregunta", "carga_hijo"],
    )


def downgrade() -> None:
    pass

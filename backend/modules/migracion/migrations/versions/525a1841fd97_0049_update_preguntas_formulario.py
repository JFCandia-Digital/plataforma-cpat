"""0049 update preguntas formulario

Revision ID: 525a1841fd97
Revises: 4cad988fb388
Create Date: 2023-08-10 12:43:45.785473

"""

from alembic import op
import sqlalchemy as sa
from utils import upsert_from


# revision identifiers, used by Alembic.
revision = "525a1841fd97"
down_revision = "4cad988fb388"
branch_labels = None
depends_on = None

target_schema = "cpat"


def upgrade() -> None:
    upsert_from("sql_scripts/data/update_20230810/preguntas.csv", "preguntas", target_schema, "id_pregunta")
    upsert_from(
        "sql_scripts/data/update_20230810/alternativas.csv",
        "alternativas",
        target_schema,
        "id_alternativa",
        fill_null_cols=["id_siguiente_pregunta", "carga_hijo"],
    )


def downgrade() -> None:
    pass

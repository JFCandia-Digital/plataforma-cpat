"""0043 update preguntas integracion

Revision ID: 9e24781732d6
Revises: 1aae8eda2970
Create Date: 2023-08-07 21:08:05.126471

"""

from alembic import op
import sqlalchemy as sa
from utils import upsert_from


# revision identifiers, used by Alembic.
revision = "9e24781732d6"
down_revision = "1aae8eda2970"
branch_labels = None
depends_on = None

target_schema = "cpat"


def upgrade() -> None:
    op.drop_column("alternativas", "solo_lectura", schema=target_schema)
    upsert_from("sql_scripts/data/update_20230807/preguntas.csv", "preguntas", target_schema, "id_pregunta")
    upsert_from(
        "sql_scripts/data/update_20230807/alternativas.csv",
        "alternativas",
        target_schema,
        "id_alternativa",
        fill_null_cols=["id_siguiente_pregunta", "carga_hijo"],
    )


def downgrade() -> None:
    op.add_column("alternativas", sa.Column("solo_lectura", sa.Boolean()), schema=target_schema)

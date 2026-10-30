"""0075 se modifica tabla preguntas

Revision ID: ba80d7e2ba3a
Revises: 428a83c8ac1a
Create Date: 2023-09-08 18:38:01.294547

"""

from alembic import op
import sqlalchemy as sa
from utils import upsert_from


# revision identifiers, used by Alembic.
revision = "ba80d7e2ba3a"
down_revision = "428a83c8ac1a"
branch_labels = None
depends_on = None

target_schema = "cpat"


def upgrade() -> None:
    upsert_from(
        "sql_scripts/data/update_20230908/preguntas.csv",
        "preguntas",
        target_schema,
        "id_pregunta",
        fill_null_cols=["grupo_id"],
    )


def downgrade() -> None:
    pass

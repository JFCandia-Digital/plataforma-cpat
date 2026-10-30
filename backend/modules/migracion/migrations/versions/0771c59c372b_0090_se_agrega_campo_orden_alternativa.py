"""0090 se agrega campo orden_alternativa

Revision ID: 0771c59c372b
Revises: 76345dd5f972
Create Date: 2023-10-05 00:42:25.209713

"""

from alembic import op
import sqlalchemy as sa
from utils import upsert_from


# revision identifiers, used by Alembic.
revision = "0771c59c372b"
down_revision = "76345dd5f972"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # agregar el campo orden alternativa a alternativas
    op.execute(
        """ALTER TABLE cpat.alternativas
            ADD orden_alternativa INT;"""
    )

    # preguntas
    upsert_from("sql_scripts/data/update_20231005/preguntas.csv", "preguntas", "cpat", "id_pregunta", ["grupo_id"])

    # alternativas
    upsert_from(
        "sql_scripts/data/update_20231005/alternativas.csv",
        "alternativas",
        "cpat",
        "id_alternativa",
        fill_null_cols=["id_siguiente_pregunta", "carga_hijo"],
    )


def downgrade() -> None:
    pass

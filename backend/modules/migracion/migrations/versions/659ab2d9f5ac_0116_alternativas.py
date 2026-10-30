"""0116 alternativas

Revision ID: 659ab2d9f5ac
Revises: f14f05dce9ce
Create Date: 2023-11-09 18:04:54.741270

"""

from alembic import op
import sqlalchemy as sa
from utils import upsert_from


# revision identifiers, used by Alembic.
revision = "659ab2d9f5ac"
down_revision = "f14f05dce9ce"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # alternativas
    upsert_from(
        "sql_scripts/data/update_20231109/alternativas.csv",
        "alternativas",
        "cpat",
        "id_alternativa",
        fill_null_cols=["id_siguiente_pregunta", "carga_hijo"],
    )


def downgrade() -> None:
    pass

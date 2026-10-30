"""0030 actualizacion preguntas

Revision ID: 1976b6bff300
Revises: fb1a4e57099e
Create Date: 2023-07-20 23:36:24.582966

"""

from alembic import op
import sqlalchemy as sa
from utils import load_data_from_csv


# revision identifiers, used by Alembic.
revision = "1976b6bff300"
down_revision = "fb1a4e57099e"
branch_labels = None
depends_on = None

target_schema = "cpat"

target_schema = "cpat"


def upgrade() -> None:

    op.execute(f"delete from {target_schema}.respuestas where id_pregunta in (40,41)")

    op.execute(f"delete from {target_schema}.alternativas where id_pregunta in ( 40, 41 )")

    op.execute(f"delete from {target_schema}.preguntas where id_pregunta in (40, 41)")


def downgrade() -> None:

    load_data_from_csv("sql_scripts/data/preguntas_202307202340.csv", "preguntas", target_schema)
    load_data_from_csv(
        "sql_scripts/data/alternativas_202307202340.csv", "alternativas", target_schema, nulls=["id_siguiente_pregunta"]
    )

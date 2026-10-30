"""0039 nuevas preguntas

Revision ID: 27a52dd89a8b
Revises: 265667d335b4
Create Date: 2023-08-01 11:18:14.712280

"""

from alembic import op
import sqlalchemy as sa
from utils import load_data_from_csv, upsert_from


# revision identifiers, used by Alembic.
revision = "27a52dd89a8b"
down_revision = "265667d335b4"
branch_labels = None
depends_on = None
target_schema = "cpat"


def upgrade() -> None:
    upsert_from("sql_scripts/data/nuevas_preguntas.csv", "preguntas", target_schema, "id_pregunta")
    # No interopera
    op.execute("update cpat.alternativas set carga_hijo = true, id_preguntas_hijas = '84' where id_alternativa = 143")

    op.execute(
        "update cpat.alternativas set carga_hijo = true, id_pregunta=84,\
                labels='No está el certificado', id_preguntas_hijas = '86' where id_alternativa = 207"
    )


def downgrade() -> None:
    # op.execute('delete from cpat.preguntas where id_pregunta in (80,84,85,86,87,88,89,90,91)')
    pass

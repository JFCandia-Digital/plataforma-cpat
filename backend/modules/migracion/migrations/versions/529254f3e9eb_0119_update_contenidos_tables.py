"""0119 update Contenidos tables

Revision ID: 529254f3e9eb
Revises: afb1956c32b4
Create Date: 2023-11-15 16:29:24.988100

"""

from alembic import op
import sqlalchemy as sa
from utils import load_data_from_csv
from utils import upsert_from


# revision identifiers, used by Alembic.
revision = "529254f3e9eb"
down_revision = "afb1956c32b4"
branch_labels = None
depends_on = None


def upgrade() -> None:
    schema = "cpat"

    # empty 'doc_ayuda' table of cpat schema
    op.execute("TRUNCATE TABLE cpat.doc_ayuda RESTART IDENTITY CASCADE")
    # Table doc_ayuda (load_data_from_csv)
    load_data_from_csv("sql_scripts/data/update_20231115/doc_ayuda_202311091218.csv", "doc_ayuda", schema)

    # Table preguntas (upsert_from)
    upsert_from(
        "sql_scripts/data/update_20231115/preguntas_202311091219.csv", "preguntas", schema, "id_pregunta", ["grupo_id"]
    )

    # Table alternativas (upsert_from)
    upsert_from(
        "sql_scripts/data/update_20231115/alternativas_202311091217.csv",
        "alternativas",
        schema,
        "id_alternativa",
        fill_null_cols=["id_siguiente_pregunta", "carga_hijo"],
    )

    # Table documentos (upsert_from)
    upsert_from(
        "sql_scripts/data/update_20231115/documentos_202311091218.csv",
        "documentos",
        target_schema=schema,
        key="id",
        fill_null_cols=["document_type", "document_location"],
    )

    # empty 'faq' table of cpat schema
    op.execute("TRUNCATE TABLE cpat.faq RESTART IDENTITY CASCADE")
    # Table faq (upsert_from)
    upsert_from("sql_scripts/data/update_20231115/faq_202311091218.csv", "faq", target_schema=schema, key="id")


def downgrade() -> None:
    pass

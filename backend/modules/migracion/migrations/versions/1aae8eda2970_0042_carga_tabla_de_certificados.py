"""0042 carga tabla de certificados

Revision ID: 1aae8eda2970
Revises: c4f72e6687ad
Create Date: 2023-08-04 10:16:27.305124

"""

from alembic import op
import sqlalchemy as sa
from utils import load_data_from_csv


# revision identifiers, used by Alembic.
revision = "1aae8eda2970"
down_revision = "c4f72e6687ad"
branch_labels = None
depends_on = None


target_schema = "cpat"


def upgrade() -> None:
    # CÓDIGO TRÁMITE,CERTIFICADO,INSTITUCIÓN,CÓDIGO INSTITUCIÓN,ESTADO,FECHA CREACIÓN
    op.create_table(
        "certificados",
        sa.Column("codigo_tramite", sa.String(), primary_key=True),
        sa.Column("certificado", sa.String()),
        sa.Column("institucion", sa.String()),
        sa.Column("codigo_institucion", sa.String()),
        sa.Column("estado", sa.String()),
        schema=target_schema,
    )
    op.create_index(
        "institucion_cert_idx", "certificados", columns=["codigo_institucion", "codigo_tramite"], schema=target_schema
    )

    load_data_from_csv("sql_scripts/data/listado_certificados_2023.csv", "certificados", target_schema)


def downgrade() -> None:
    op.drop_table("certificados", schema=target_schema)

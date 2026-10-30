"""0045 cambio perfiles

Revision ID: 1d4ac7c02be1
Revises: 8887804afbad
Create Date: 2023-08-09 17:09:11.226150

"""

from alembic import op
import sqlalchemy as sa
from utils import load_data_from_csv

# revision identifiers, used by Alembic.
revision = "1d4ac7c02be1"
down_revision = "8887804afbad"
branch_labels = None
depends_on = None

target_schema = "cpat"


def upgrade() -> None:
    op.execute("""update cpat.perfiles set etiqueta = 'Editor' where id = 4 ;""")

    op.execute("""delete from cpat.accesos ;""")
    op.execute("""delete from cpat.rutas ;""")

    op.add_column("rutas", sa.Column("etiqueta", sa.String, nullable=True), schema="cpat")

    load_data_from_csv("sql_scripts/data/rutas2.csv", "rutas", target_schema)
    load_data_from_csv(
        "sql_scripts/data/accesos2.csv",
        "accesos",
        target_schema,
        ["lectura", "escritura", "modificacion", "eliminacion"],
    )


def downgrade() -> None:
    op.execute("""delete from cpat.accesos ;""")
    op.execute("""delete from cpat.rutas ;""")

    op.drop_column("rutas", "etiqueta", schema="cpat")

    load_data_from_csv("sql_scripts/data/rutas2_rollback.csv", "rutas", target_schema)

    load_data_from_csv("sql_scripts/data/accesos2_rollback.csv", "accesos", target_schema)

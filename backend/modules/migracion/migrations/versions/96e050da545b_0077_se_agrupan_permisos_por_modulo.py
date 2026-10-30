"""0077 se agrupan permisos por modulo

Revision ID: 96e050da545b
Revises: ba6ac48aa899
Create Date: 2023-09-11 17:51:16.281391

"""

from alembic import op
import sqlalchemy as sa
from utils import load_data_from_csv

# revision identifiers, used by Alembic.
revision = "96e050da545b"
down_revision = "ba6ac48aa899"
branch_labels = None
depends_on = None
target_schema = "cpat"


def upgrade() -> None:
    op.execute("delete from cpat.accesos;")
    op.execute("delete from cpat.rutas;")
    op.execute("delete from cpat.modulos;")

    load_data_from_csv("sql_scripts/data/update_20230911/modulos2.csv", "modulos", target_schema)
    load_data_from_csv("sql_scripts/data/update_20230911/rutas2.csv", "rutas", target_schema)
    load_data_from_csv(
        "sql_scripts/data/update_20230911/accesos2.csv",
        "accesos",
        target_schema,
        ["ver", "agregar", "editar", "borrar", "eliminar", "validar_enviar", "descargar"],
    )


def downgrade() -> None:
    op.execute("delete from cpat.accesos;")
    op.execute("delete from cpat.rutas;")
    op.execute("delete from cpat.modulos;")

    load_data_from_csv("sql_scripts/data/update_20230911/modulos.csv", "modulos", target_schema)
    load_data_from_csv("sql_scripts/data/update_20230911/rutas.csv", "rutas", target_schema)
    load_data_from_csv(
        "sql_scripts/data/update_20230911/accesos.csv",
        "accesos",
        target_schema,
        ["ver", "agregar", "editar", "borrar", "eliminar", "validar_enviar", "descargar"],
    )

"""0076 se cambian permisos

Revision ID: ba6ac48aa899
Revises: ba80d7e2ba3a
Create Date: 2023-09-11 15:22:47.683038

"""

from alembic import op
import sqlalchemy as sa
from utils import load_data_from_csv

# revision identifiers, used by Alembic.
revision = "ba6ac48aa899"
down_revision = "ba80d7e2ba3a"
branch_labels = None
depends_on = None
target_schema = "cpat"


def upgrade() -> None:
    op.execute("delete from cpat.accesos;")
    op.execute("delete from cpat.rutas;")
    op.execute("delete from cpat.modulos;")
    op.execute("alter table cpat.modulos drop column politicas;")

    load_data_from_csv("sql_scripts/data/update_20230911/modulos.csv", "modulos", target_schema)
    load_data_from_csv("sql_scripts/data/update_20230911/rutas.csv", "rutas", target_schema)
    load_data_from_csv(
        "sql_scripts/data/update_20230911/accesos.csv",
        "accesos",
        target_schema,
        ["ver", "agregar", "editar", "borrar", "eliminar", "validar_enviar", "descargar"],
    )


def downgrade() -> None:
    op.execute("delete from cpat.accesos;")
    op.execute("delete from cpat.rutas;")
    op.execute("delete from cpat.modulos;")
    op.execute("alter table cpat.modulos add column politicas varchar;")

    load_data_from_csv("sql_scripts/data/modulos.csv", "modulos", target_schema)
    load_data_from_csv("sql_scripts/data/rutas3.csv", "rutas", target_schema)
    load_data_from_csv(
        "sql_scripts/data/accesos3.csv",
        "accesos",
        target_schema,
        ["ver", "agregar", "editar", "borrar", "eliminar", "validar_enviar", "descargar"],
    )

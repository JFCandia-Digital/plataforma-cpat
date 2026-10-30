"""0067 cambio perfiles CP-411

Revision ID: 9931099a47d2
Revises: 5940393fc76a
Create Date: 2023-09-05 18:53:27.939377

"""

from alembic import op
import sqlalchemy as sa
from utils import load_data_from_csv


# revision identifiers, used by Alembic.
revision = "9931099a47d2"
down_revision = "5940393fc76a"
branch_labels = None
depends_on = None
target_schema = "cpat"


def upgrade() -> None:
    op.execute("drop table cpat.accesos;")
    op.execute("drop table cpat.rutas;")

    op.create_table(
        "modulos",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("modulo", sa.String, nullable=False),
        sa.Column("politicas", sa.String, nullable=False),
        sa.Column("mostrar", sa.Boolean, nullable=False),
        schema=target_schema,
    )
    op.create_table(
        "rutas",
        sa.Column("modulo_id", sa.Integer, sa.ForeignKey("cpat.modulos.id")),
        sa.Column("ruta", sa.String, nullable=False),
        sa.Column("politicas", sa.String, nullable=False),
        schema=target_schema,
    )
    op.create_table(
        "accesos",
        sa.Column("perfil_id", sa.Integer, sa.ForeignKey("cpat.perfiles.id"), primary_key=True),
        sa.Column("modulo_id", sa.Integer, sa.ForeignKey("cpat.modulos.id"), primary_key=True),
        sa.Column("ver", sa.Boolean, nullable=True),
        sa.Column("agregar", sa.Boolean, nullable=True),
        sa.Column("editar", sa.Boolean, nullable=True),
        sa.Column("borrar", sa.Boolean, nullable=True),
        sa.Column("eliminar", sa.Boolean, nullable=True),
        sa.Column("validar_enviar", sa.Boolean, nullable=True),
        sa.Column("descargar", sa.Boolean, nullable=True),
        schema=target_schema,
    )

    load_data_from_csv("sql_scripts/data/modulos.csv", "modulos", target_schema)
    load_data_from_csv("sql_scripts/data/rutas3.csv", "rutas", target_schema)
    load_data_from_csv(
        "sql_scripts/data/accesos3.csv",
        "accesos",
        target_schema,
        ["ver", "agregar", "editar", "borrar", "eliminar", "validar_enviar", "descargar"],
    )


def downgrade() -> None:
    op.execute("drop table cpat.accesos;")
    op.execute("drop table cpat.rutas;")
    op.execute("drop table cpat.modulos;")

    op.create_table(
        "rutas",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("dominio", sa.String, nullable=False),
        sa.Column("ruta", sa.String, nullable=False),
        sa.Column("politicas ", sa.String, nullable=False),
        sa.Column("etiqueta", sa.String, nullable=False),
        schema=target_schema,
    )
    op.create_table(
        "accesos",
        sa.Column("perfil_id", sa.Integer, sa.ForeignKey("cpat.perfiles.id"), primary_key=True),
        sa.Column("dominio", sa.Integer, sa.ForeignKey("cpat.rutas.id"), primary_key=True),
        sa.Column("lectura", sa.Boolean, nullable=True),
        sa.Column("escritura", sa.Boolean, nullable=True),
        sa.Column("modificacion", sa.Boolean, nullable=True),
        sa.Column("eliminacion", sa.Boolean, nullable=True),
        schema=target_schema,
    )

    op.execute("""delete from cpat.accesos ;""")
    op.execute("""delete from cpat.rutas ;""")

    load_data_from_csv("sql_scripts/data/rutas2.csv", "rutas", target_schema)
    load_data_from_csv(
        "sql_scripts/data/accesos2.csv",
        "accesos",
        target_schema,
        ["lectura", "escritura", "modificacion", "eliminacion"],
    )

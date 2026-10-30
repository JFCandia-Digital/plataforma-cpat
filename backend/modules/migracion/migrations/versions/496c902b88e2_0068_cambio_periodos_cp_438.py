"""0068 cambio periodos CP-438

Revision ID: 496c902b88e2
Revises: 9931099a47d2
Create Date: 2023-09-05 20:16:37.218960

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "496c902b88e2"
down_revision = "9931099a47d2"
branch_labels = None
depends_on = None
target_schema = "cpat"


def upgrade() -> None:
    op.create_table(
        "estado_periodos",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("estado", sa.String, nullable=False),
        schema=target_schema,
    )
    op.execute("insert into cpat.estado_periodos(id, estado) values (1, 'En proceso');")
    op.execute("insert into cpat.estado_periodos(id, estado) values (2, 'En validación por la autoridad');")
    op.execute("insert into cpat.estado_periodos(id, estado) values (3, 'Rechazado por la autoridad');")
    op.execute("insert into cpat.estado_periodos(id, estado) values (4, 'Aprobado por la autoridad');")
    op.execute("insert into cpat.estado_periodos(id, estado) values (5, 'Enviado por el CTD');")
    op.execute("insert into cpat.estado_periodos(id, estado) values (6, 'Habilitado por la DGD');")
    op.execute("insert into cpat.estado_periodos(id, estado) values (7, 'Cerrado por la DGD');")

    op.execute("alter table cpat.periodos_instituciones drop column estado;")

    op.execute(
        "alter table cpat.periodos_instituciones add column estado int not null default 1 CONSTRAINT periodos_instituciones_estado_fkey REFERENCES cpat.estado_periodos(id);"
    )
    op.execute("alter table cpat.periodos_instituciones add column fecha_cierre timestamp;")


def downgrade() -> None:
    op.execute("alter table cpat.periodos_instituciones drop column estado;")
    op.execute("alter table cpat.periodos_instituciones drop column fecha_cierre;")

    op.execute("alter table cpat.periodos_instituciones add column estado varchar;")
    op.execute("drop table cpat.estado_periodos;")

"""0027 caracterizacion refractor

Revision ID: a731487419df
Revises: 21a4c7d2648b
Create Date: 2023-07-20 17:35:09.631185

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "a731487419df"
down_revision = "21a4c7d2648b"
branch_labels = None
depends_on = None


target_schema = "cpat"


def upgrade() -> None:

    # modificar la tabla de preguntas actual
    op.add_column("preguntas", sa.Column("secuencia", sa.Integer(), default=0), schema=target_schema)
    op.alter_column("preguntas", "id_integracion", new_column_name="accion", type_=sa.String(), schema=target_schema)
    op.drop_constraint("alternativas_id_accion_fkey", "alternativas", schema="cpat")
    op.drop_table("acciones", schema="cpat")
    op.add_column("procedimiento_administrativo", sa.Column("codigo_integracion", sa.String(50)), schema=target_schema)
    op.execute(f"CREATE SEQUENCE {target_schema}.codigo_pa_seq start 1001")


def downgrade() -> None:

    op.drop_column("preguntas", "secuencia", schema=target_schema)
    # op.alter_column('preguntas','accion',new_column_name='id_integracion',type_=sa.Integer(),schema=target_schema)
    op.create_table(
        "acciones",
        sa.Column("id_accion", sa.Integer(), primary_key=True),
        sa.Column("nombre_sistema", sa.String(255)),
        schema="cpat",
    )
    op.drop_column("procedimiento_administrativo", "codigo_integracion", schema=target_schema)
    op.execute(f"DROP SEQUENCE {target_schema}.codigo_pa_seq")

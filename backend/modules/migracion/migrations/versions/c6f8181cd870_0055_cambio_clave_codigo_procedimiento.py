"""0055 cambio clave codigo procedimiento

Revision ID: c6f8181cd870
Revises: 16af12400edf
Create Date: 2023-08-21 21:51:41.660069

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "c6f8181cd870"
down_revision = "16af12400edf"
branch_labels = None
depends_on = None

target_schema = "cpat"


def upgrade():
    op.add_column(
        "procedimiento_administrativo",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        schema=target_schema,
    )

    # Elimina el FK de preguntas
    op.execute("alter table cpat.respuestas drop constraint  if exists respuestas_codigo_procedimiento_fkey")

    op.add_column("respuestas", sa.Column("id_procedimiento", sa.Integer()), schema=target_schema)
    # Actualiza los procedimientos con sus respuestas
    qry = """
        update cpat.respuestas a 
            set id_procedimiento = pa.id  
        from ( select p.id,p.codigo_procedimiento from cpat.procedimiento_administrativo p ) pa
        where a.codigo_procedimiento = pa.codigo_procedimiento
        """
    op.execute(qry)

    op.execute(
        "alter table cpat.procedimiento_administrativo drop constraint  if exists procedimiento_administrativo_pkey"
    )

    op.create_primary_key("pa_pkey", "procedimiento_administrativo", columns=["id"], schema=target_schema)
    op.create_foreign_key(
        "respuestas_pa_fkey",
        "respuestas",
        "procedimiento_administrativo",
        ["id_procedimiento"],
        ["id"],
        source_schema=target_schema,
        referent_schema=target_schema,
        onupdate="Cascade",
        ondelete="Cascade",
    )

    op.drop_column("procedimiento_administrativo", "codigo_integracion", schema=target_schema)
    op.drop_column("procedimiento_administrativo", "cerrado", schema=target_schema)
    op.alter_column("procedimiento_administrativo", "codigo_procedimiento", nullable=True, schema=target_schema)

    op.create_unique_constraint(
        "codigo_procedimiento_unq", "procedimiento_administrativo", ["codigo_procedimiento"], schema=target_schema
    )


def downgrade() -> None:
    op.drop_constraint("respuestas_pa_fkey", "respuestas", schema=target_schema)
    op.drop_constraint("codigo_procedimiento_unq", "procedimiento_administrativo", schema=target_schema)
    op.add_column(
        "procedimiento_administrativo",
        sa.Column("codigo_integracion", sa.String(), nullable=True),
        schema=target_schema,
    )
    op.add_column("procedimiento_administrativo", sa.Column("cerrado", sa.Boolean()), schema=target_schema)
    op.drop_column("procedimiento_administrativo", "id", schema=target_schema)
    op.drop_column("respuestas", "id_procedimiento", schema=target_schema)
    op.create_primary_key(
        "procedimiento_administrativo_pkey",
        "procedimiento_administrativo",
        ["codigo_procedimiento"],
        schema=target_schema,
    )
    op.create_foreign_key(
        "respuestas_codigo_procedimiento_fkey",
        "respuestas",
        "procedimiento_administrativo",
        ["codigo_procedimiento"],
        ["codigo_procedimiento"],
        source_schema=target_schema,
        referent_schema=target_schema,
    )

"""tabla_auditoria

Revision ID: 13e890a986cd
Revises: 7b27632b2cb3
Create Date: 2023-10-25 11:05:28.795898

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "13e890a986cd"
down_revision = "7b27632b2cb3"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "auditoria",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("usuario_id", sa.Integer, nullable=False),
        sa.Column("institucion_id", sa.Integer, nullable=False),
        sa.Column("seccion", sa.String, nullable=False),
        sa.Column("periodo_id", sa.Integer, nullable=True),
        sa.Column("nombre_periodo", sa.String, nullable=False),
        sa.Column("registro_afectado", sa.Integer, nullable=False),
        sa.Column("detalle", sa.JSON, nullable=True),
        sa.Column("direccion_ip", sa.String, nullable=False),
        sa.Column("fecha_creacion", sa.TIMESTAMP, nullable=False),
        schema="cpat",
    )


def downgrade() -> None:
    op.drop_table("auditoria", schema="cpat")

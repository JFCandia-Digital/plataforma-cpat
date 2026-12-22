"""0178_agregar_rut_modificacion_procedimiento_administrativo

Revision ID: 674b58409007
Revises: 2c83c824506d
Create Date: 2026-12-22 13:18:28.060712

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '674b58409007'
down_revision = '2c83c824506d'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "procedimiento_administrativo",
        sa.Column("rut_modificacion", sa.Integer(), nullable=True),
        schema="cpat",
    )
    op.create_foreign_key(
        "fk_procedimiento_administrativo_rut_modificacion_usuarios",
        "procedimiento_administrativo",
        "usuarios",
        ["rut_modificacion"],
        ["rut"],
        source_schema="cpat",
        referent_schema="cpat",
    )


def downgrade():
    op.drop_constraint(
        "fk_procedimiento_administrativo_rut_modificacion_usuarios",
        "procedimiento_administrativo",
        schema="cpat",
        type_="foreignkey",
    )
    op.drop_column(
        "procedimiento_administrativo",
        "rut_modificacion",
        schema="cpat",
    )
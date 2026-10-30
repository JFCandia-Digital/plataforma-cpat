"""0024_creacion_tabla_grupos

Revision ID: 89e216724999
Revises: f2478e07ef3c
Create Date: 2023-07-13 22:42:31.189001

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "89e216724999"
down_revision = "f2478e07ef3c"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "grupos",
        sa.Column("oae_id", sa.Integer, sa.ForeignKey("cpat.instituciones.id")),
        sa.Column("rut", sa.Integer, sa.ForeignKey("cpat.usuarios.rut")),
        schema="cpat",
    )


def downgrade() -> None:
    op.drop_table("grupos", schema="cpat")

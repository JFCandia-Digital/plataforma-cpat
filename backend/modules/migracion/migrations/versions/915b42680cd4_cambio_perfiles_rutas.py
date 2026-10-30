"""cambio_perfiles_rutas

Revision ID: 915b42680cd4
Revises: 0aa6875bb173
Create Date: 2023-06-28 17:47:29.976729

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "915b42680cd4"
down_revision = "0aa6875bb173"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_column("perfiles", "funciones", schema="cpat")
    op.drop_column("perfiles", "vistas", schema="cpat")

    op.add_column("rutas", sa.Column("politicas", sa.String, nullable=True), schema="cpat")


def downgrade() -> None:
    op.add_column("perfiles", sa.Column("vistas", sa.String, nullable=True), schema="cpat")
    op.add_column("perfiles", sa.Column("funciones", sa.String, nullable=True), schema="cpat")

    op.drop_column("rutas", "politicas", schema="cpat")

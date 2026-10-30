"""auditoria_elimina_nombre_periodo

Revision ID: df53cc9900e2
Revises: 8714cc339da2
Create Date: 2023-11-27 18:24:19.559990

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "df53cc9900e2"
down_revision = "8714cc339da2"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_column("auditoria", "nombre_periodo", schema="cpat")


def downgrade() -> None:
    op.add_column("auditoria", sa.Column("nombre_periodo", sa.String, nullable=True), schema="cpat")

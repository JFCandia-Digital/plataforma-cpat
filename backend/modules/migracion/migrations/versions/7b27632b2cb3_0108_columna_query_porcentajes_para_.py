"""0108 Columna Query porcentajes para reportes

Revision ID: 7b27632b2cb3
Revises: f4cef71a48e3
Create Date: 2023-10-24 18:28:59.144015

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "7b27632b2cb3"
down_revision = "f4cef71a48e3"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("indicadores", sa.Column("query_percent", sa.Text()), schema="cpat")


def downgrade() -> None:
    op.drop_column("indicadores", "quert_percent", schema="cpat")

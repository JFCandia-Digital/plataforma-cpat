"""transacciones_id_pa

Revision ID: 912a3b67a6d4
Revises: 27eee0380be7
Create Date: 2023-08-23 17:50:21.122833

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "912a3b67a6d4"
down_revision = "27eee0380be7"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("DELETE FROM cpat.transacciones;")
    op.add_column("transacciones", sa.Column("id_procedimiento", sa.Integer, nullable=False), schema="cpat")


def downgrade() -> None:
    op.drop_column("transacciones", schema="cpat")

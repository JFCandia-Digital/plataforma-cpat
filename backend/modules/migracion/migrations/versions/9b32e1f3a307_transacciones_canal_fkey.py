"""transacciones_canal_fkey

Revision ID: 9b32e1f3a307
Revises: f6b0d9a3404e
Create Date: 2023-09-04 12:03:50.772152

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "9b32e1f3a307"
down_revision = "f6b0d9a3404e"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_foreign_key(
        "transacciones_canal_fkey",
        "transacciones",
        "canales",
        ["canal"],
        ["id"],
        source_schema="cpat",
        referent_schema="cpat",
    )


def downgrade() -> None:
    op.drop_constraint("transacciones_canal_fkey", "transacciones", type_="foreignkey", schema="cpat")

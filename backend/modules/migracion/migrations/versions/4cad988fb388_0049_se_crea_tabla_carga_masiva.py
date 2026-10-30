"""0049 se crea tabla carga masiva

Revision ID: 4cad988fb388
Revises: c3bcfc3c53cc
Create Date: 2023-08-10 13:08:45.371463

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "4cad988fb388"
down_revision = "c3bcfc3c53cc"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "carga_masiva",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("archivo", sa.String, nullable=False),
        sa.Column("usuario", sa.String, nullable=False),
        sa.Column("modulo", sa.String, nullable=True),
        sa.Column("fecha", sa.DateTime, nullable=False),
        schema="cpat",
    )


def downgrade() -> None:
    op.drop_table("carga_masiva", schema="cpat")

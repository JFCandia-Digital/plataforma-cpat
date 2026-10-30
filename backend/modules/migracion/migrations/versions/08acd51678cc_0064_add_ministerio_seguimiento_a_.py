"""0064 add_ministerio_seguimiento_a_instituciones

Revision ID: 08acd51678cc
Revises: 2c0f0ad95fd1
Create Date: 2023-08-31 11:08:26.961513

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "08acd51678cc"
down_revision = "2c0f0ad95fd1"
branch_labels = None
depends_on = None

target_schema = "cpat"


def upgrade() -> None:
    op.add_column("instituciones", sa.Column("ministerio_seguimiento", sa.String, nullable=True), schema=target_schema)


def downgrade() -> None:
    op.drop_column("instituciones", "ministerio_seguimiento", schema=target_schema)

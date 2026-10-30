"""0028 campo acciones alternativas

Revision ID: 75589be1ec0d
Revises: a731487419df
Create Date: 2023-07-20 18:30:34.575611

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "75589be1ec0d"
down_revision = "a731487419df"
branch_labels = None
depends_on = None

target_schema = "cpat"


def upgrade() -> None:
    op.add_column("alternativas", sa.Column("acciones", sa.String(), nullable=True), schema=target_schema)
    op.drop_column("alternativas", "id_accion", schema=target_schema)


def downgrade() -> None:
    op.add_column("alternativas", sa.Column("id_accion", sa.Integer(), nullable=True), schema=target_schema)
    op.drop_column("alternativas", "acciones", schema=target_schema)

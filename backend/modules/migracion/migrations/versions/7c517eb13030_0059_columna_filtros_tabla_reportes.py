"""0059 columna filtros tabla reportes

Revision ID: 7c517eb13030
Revises: 0f4237aa7690
Create Date: 2023-08-24 15:01:22.441750

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "7c517eb13030"
down_revision = "0f4237aa7690"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("reportes", schema="cpat") as batch_op:
        batch_op.add_column(sa.Column("filtros", sa.JSON(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("reportes", schema="cpat") as batch_op:
        batch_op.drop_column("filtros")

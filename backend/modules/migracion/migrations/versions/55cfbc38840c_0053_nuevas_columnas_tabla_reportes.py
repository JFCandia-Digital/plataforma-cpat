"""0053 nuevas columnas tabla reportes

Revision ID: 55cfbc38840c
Revises: bc7a32da43c9
Create Date: 2023-08-16 15:51:57.334226

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "55cfbc38840c"
down_revision = "bc7a32da43c9"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("reportes", schema="cpat") as batch_op:
        batch_op.add_column(sa.Column("descripcion", sa.String(length=255), nullable=True))
        batch_op.add_column(sa.Column("documento", sa.Boolean(), nullable=True))
        batch_op.add_column(sa.Column("acronimo", sa.String(length=15), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("reportes", schema="cpat") as batch_op:
        batch_op.drop_column("acronimo")
        batch_op.drop_column("documento")
        batch_op.drop_column("descripcion")

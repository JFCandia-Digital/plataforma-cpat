"""0062 columna codigo rnt

Revision ID: 3e2f592a9fea
Revises: dad362837de2
Create Date: 2023-08-30 16:09:46.922414

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "3e2f592a9fea"
down_revision = "dad362837de2"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("procedimiento_administrativo", schema="cpat") as batch_op:
        batch_op.add_column(sa.Column("codigo_rnt", sa.String(length=64), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("procedimiento_administrativo", schema="cpat") as batch_op:
        batch_op.drop_column("codigo_rnt")

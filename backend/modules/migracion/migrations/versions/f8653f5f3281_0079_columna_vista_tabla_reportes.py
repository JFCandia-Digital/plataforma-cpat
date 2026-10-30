"""0079 columna vista tabla reportes

Revision ID: f8653f5f3281
Revises: 74632fa771f2
Create Date: 2023-09-13 17:30:39.364562

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "f8653f5f3281"
down_revision = "74632fa771f2"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("reportes", schema="cpat") as batch_op:
        batch_op.add_column(sa.Column("vista", sa.String(length=64), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("reportes", schema=None) as batch_op:
        batch_op.drop_column("vista")

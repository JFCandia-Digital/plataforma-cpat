"""0063 constarint codigo rnt

Revision ID: 2c0f0ad95fd1
Revises: 3e2f592a9fea
Create Date: 2023-08-30 16:44:17.669550

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "2c0f0ad95fd1"
down_revision = "3e2f592a9fea"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("procedimiento_administrativo", schema="cpat") as batch_op:
        batch_op.create_unique_constraint(None, ["codigo_rnt"])


def downgrade() -> None:
    with op.batch_alter_table("procedimiento_administrativo", schema="cpat") as batch_op:
        batch_op.drop_constraint(None, type_="unique")

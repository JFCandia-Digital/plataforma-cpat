"""0058 columna admin para tabla reportes

Revision ID: 0f4237aa7690
Revises: 912a3b67a6d4
Create Date: 2023-08-23 18:17:14.213320

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "0f4237aa7690"
down_revision = "912a3b67a6d4"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("reportes", schema="cpat") as batch_op:
        batch_op.add_column(sa.Column("solo_admin", sa.Boolean(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("reportes", schema="cpat") as batch_op:
        batch_op.drop_column("solo_admin")

"""0046 add flag completado a pa

Revision ID: ce921151c2ad
Revises: b78b55933b43
Create Date: 2023-08-09 17:22:25.812031

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "ce921151c2ad"
down_revision = "b78b55933b43"
branch_labels = None
depends_on = None

target_schema = "cpat"


def upgrade() -> None:
    op.add_column("procedimiento_administrativo", sa.Column("cerrado", sa.Boolean()), schema=target_schema)


def downgrade() -> None:
    op.drop_column("procedimiento_administrativo", "cerrado", schema=target_schema)

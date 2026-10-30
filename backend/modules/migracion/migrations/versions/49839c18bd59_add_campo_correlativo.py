"""add campo correlativo

Revision ID: 49839c18bd59
Revises: e8bb09a406f2
Create Date: 2023-06-20 18:16:06.267458

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "49839c18bd59"
down_revision = "e8bb09a406f2"
branch_labels = None
depends_on = None


def upgrade() -> None:

    op.add_column("procedimiento_administrativo", sa.Column("correlativo", sa.String(5), nullable=True), schema="cpat")


def downgrade() -> None:
    op.drop_column("procedimiento_administrativo", schema="cpat")

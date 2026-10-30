"""0043 campo is_active table notifications

Revision ID: ba4d423e9994
Revises: 1aae8eda2970
Create Date: 2023-08-07 14:35:30.872905

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "ba4d423e9994"
down_revision = "1aae8eda2970"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("notifications", sa.Column("is_active", sa.Boolean(), nullable=True), schema="cpat")


def downgrade() -> None:
    op.drop_column("notifications", "is_active", schema="cpat")

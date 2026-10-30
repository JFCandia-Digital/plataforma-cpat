"""fix migracion 39

Revision ID: bc7e5d5e6821
Revises: 27a52dd89a8b, 90b8d190977a
Create Date: 2023-08-02 17:03:51.639647

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "bc7e5d5e6821"
down_revision = ("27a52dd89a8b", "90b8d190977a")
branch_labels = None
depends_on = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass

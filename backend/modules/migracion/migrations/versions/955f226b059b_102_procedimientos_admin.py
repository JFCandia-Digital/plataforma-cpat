"""102 procedimientos_admin

Revision ID: 955f226b059b
Revises: 69409ef4bc17
Create Date: 2023-10-16 11:08:34.865291

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "955f226b059b"
down_revision = "69409ef4bc17"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # empty table cpat.procedimientos_administrativos
    op.execute("delete from cpat.procedimiento_administrativo where id is not null;")


def downgrade() -> None:
    pass

"""0073 se agrega primer_ingreso a usuarios

Revision ID: e9040f788b4b
Revises: 37ae6abc7e84
Create Date: 2023-09-07 15:56:44.298547

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "e9040f788b4b"
down_revision = "37ae6abc7e84"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("alter table cpat.usuarios add column primer_ingreso boolean default false;")


def downgrade() -> None:
    op.execute("alter table cpat.usuarios drop column primer_ingreso;")

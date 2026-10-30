"""0072 atributo clonable para preguntas

Revision ID: 37ae6abc7e84
Revises: f76758faf41e
Create Date: 2023-09-07 15:28:24.382925

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "37ae6abc7e84"
down_revision = "f76758faf41e"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("preguntas", sa.Column("clonable", sa.Boolean()), schema="cpat")
    op.execute("update cpat.preguntas set clonable=false")


def downgrade() -> None:
    op.drop_column("preguntas", "clonable", schema="cpat")

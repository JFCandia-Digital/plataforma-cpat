"""0071 id grupo para controles anidados

Revision ID: f76758faf41e
Revises: 6179963bb1e2
Create Date: 2023-09-07 15:20:07.973470

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "f76758faf41e"
down_revision = "6179963bb1e2"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("preguntas", sa.Column("grupo_id", sa.Integer()), schema="cpat")


def downgrade() -> None:
    op.drop_column("preguntas", "grupo_id", schema="cpat")

"""0060 constraint para tabla respuestas

Revision ID: 80f93cf8cebb
Revises: 7c517eb13030
Create Date: 2023-08-28 12:03:41.565577

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "80f93cf8cebb"
down_revision = "7c517eb13030"
branch_labels = None
depends_on = None

target_schema = "cpat"


def upgrade() -> None:
    op.create_unique_constraint(
        "respuestas_unq", "respuestas", ["id_procedimiento", "id_alternativa", "id_pregunta"], schema=target_schema
    )


def downgrade() -> None:
    op.drop_constraint("respuestas_unq", "respuestas", schema=target_schema)

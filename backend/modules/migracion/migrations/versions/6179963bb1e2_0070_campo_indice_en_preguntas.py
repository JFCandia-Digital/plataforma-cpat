"""0070 campo indice en preguntas

Revision ID: 6179963bb1e2
Revises: 8aa358255514
Create Date: 2023-09-06 18:18:57.928990

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "6179963bb1e2"
down_revision = "8aa358255514"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_constraint("respuestas_unq", "respuestas", schema="cpat")
    op.add_column("respuestas", sa.Column("indice", sa.Integer(), default=1), schema="cpat")
    op.create_unique_constraint(
        "respuestas_unq", "respuestas", ["id_procedimiento", "id_alternativa", "id_pregunta", "indice"], schema="cpat"
    )
    op.execute("update cpat.respuestas set indice = 1")
    op.alter_column("respuestas", "indice", nullable=False, schema="cpat")


def downgrade() -> None:
    op.drop_constraint("respuestas_unq", "respuestas", schema="cpat")
    op.drop_column("respuestas", "indice", schema="cpat")
    op.create_unique_constraint(
        "respuestas_unq", "respuestas", ["id_procedimiento", "id_alternativa", "id_pregunta"], schema="cpat"
    )

"""0140 fix_pregunta_nvl_digitalizacion

Revision ID: 5081334ccca4
Revises: aa1e5b15cef9
Create Date: 2023-12-26 20:48:14.068811

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "5081334ccca4"
down_revision = "aa1e5b15cef9"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("update cpat.alternativas set index_alt = 1 where id_pregunta = 23 and id_alternativa = 83;")
    op.execute("update cpat.alternativas set index_alt = 1 where id_pregunta = 23 and id_alternativa = 84;")
    op.execute("update cpat.alternativas set index_alt = 1 where id_pregunta = 23 and id_alternativa = 85;")
    op.execute("update cpat.alternativas set index_alt = 1 where id_pregunta = 23 and id_alternativa = 86;")
    op.execute("update cpat.alternativas set index_alt = 1 where id_pregunta = 23 and id_alternativa = 87;")
    op.execute("update cpat.alternativas set index_alt = 1 where id_pregunta = 23 and id_alternativa = 88;")


def downgrade() -> None:
    pass

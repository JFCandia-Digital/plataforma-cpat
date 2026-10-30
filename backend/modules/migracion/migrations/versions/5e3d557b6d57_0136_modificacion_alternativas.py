"""0136 Modificacion_alternativas

Revision ID: 5e3d557b6d57
Revises: 31fe37839262
Create Date: 2023-12-26 14:02:34.315569

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "5e3d557b6d57"
down_revision = "31fe37839262"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE cpat.alternativas ADD index_alt integer;")
    op.execute("ALTER TABLE cpat.respuestas ADD index_alternativa integer;")
    op.execute("ALTER TABLE cpat.respuestas ADD texto_libre TEXT;")
    op.execute("ALTER TABLE cpat.respuestas DROP CONSTRAINT respuestas_unq;")
    op.execute(
        "ALTER TABLE cpat.respuestas ADD CONSTRAINT respuestas_unq UNIQUE (id_procedimiento,id_pregunta,index_alternativa);"
    )


def downgrade() -> None:
    op.execute("ALTER TABLE cpat.alternativas DROP COLUMN index;")
    op.execute("ALTER TABLE cpat.respuestas DROP COLUMN index_alternativa;")
    op.execute("ALTER TABLE cpat.respuestas DROP COLUMN texto_libre;")
    op.execute("ALTER TABLE cpat.respuestas DROP CONSTRAINT respuestas_unq;")
    op.execute(
        "ALTER TABLE cpat.respuestas ADD CONSTRAINT respuestas_unq UNIQUE (id_procedimiento,id_pregunta,id_alternativa,indice,index_alternativa);"
    )

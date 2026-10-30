"""00139 Modificacion alternativas

Revision ID: 47f249c6bd14
Revises: 5081334ccca4
Create Date: 2024-01-09 09:37:10.099118

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "47f249c6bd14"
down_revision = "5081334ccca4"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("DELETE FROM cpat.alternativas WHERE id_alternativa in (219,240);")
    op.execute(
        "insert into cpat.alternativas (id_pregunta,id_alternativa,labels,institucion,carga_hijo,id_siguiente_pregunta,descripcion,id_preguntas_hijas,acciones,valor_defecto,orden_alternativa,index_alt) values (86,283,'texto-libre','',FALSE,NULL,'','[]','','',1,1)"
    )

    op.execute("ALTER TABLE cpat.respuestas ADD COLUMN id SERIAL;")
    op.execute("ALTER TABLE cpat.respuestas ADD CONSTRAINT id_unique UNIQUE (id);")
    op.execute("UPDATE cpat.respuestas SET id = DEFAULT;")


def downgrade() -> None:
    op.execute("ALTER TABLE cpat.respuestas DROP CONSTRAINT id_unique;")
    op.execute("ALTER TABLE cpat.respuestas DROP COLUMN id;")

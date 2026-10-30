"""0088 delete alternative id 183

Revision ID: 1dd7cdd6cbe7
Revises: ffd720ec2eb5
Create Date: 2023-10-02 21:33:55.016031

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "1dd7cdd6cbe7"
down_revision = "ffd720ec2eb5"
branch_labels = None
depends_on = None


def upgrade() -> None:

    op.execute("delete from cpat.respuestas where id_alternativa = 183;")

    op.execute("delete from cpat.alternativas where id_alternativa = 183;")


def downgrade() -> None:
    op.execute("""
        INSERT INTO cpat.alternativas (id_pregunta,labels,institucion,carga_hijo,id_siguiente_pregunta,descripcion,id_preguntas_hijas,acciones,valor_defecto) VALUES
	    (32,'No dispone de plataformas electrónicas que soporten el procedimiento administrativo y/o trámite','',true,NULL,'','[]','','');
               """)

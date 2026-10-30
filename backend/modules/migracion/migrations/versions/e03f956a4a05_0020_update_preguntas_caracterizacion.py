"""0020 update preguntas caracterizacion

Revision ID: e03f956a4a05
Revises: 79d066f3e4de
Create Date: 2023-07-11 11:48:21.104684

"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy import update


# revision identifiers, used by Alembic.
revision = "e03f956a4a05"
down_revision = "79d066f3e4de"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Eliminar la pregunta 22 que corresponde a la 15"""
    op.execute("delete from cpat.respuestas p where p.id_pregunta = 22")
    op.execute("delete from cpat.preguntas p where p.id_pregunta = 22")
    """Pregutna 30, debe ser text solo númerico"""

    op.execute("update cpat.preguntas set tipo_respuesta_render = 'number' where id_pregunta = 30")
    """modificación del id 28"""
    op.execute("insert into cpat.alternativas (id_pregunta, id_alternativa, labels) values (28, 200, 'Ambos' )")
    """Modificación para la pregunta 33"""
    op.execute("update cpat.preguntas set tipo_respuesta_render = 'multiple-options' where id_pregunta = 33")
    """Eliminar pregunta 40 (tiene hijos) """

    """Cambiar hortografía"""
    op.execute("update cpat.alternativas set labels= 'Ambos medios, físicos y eléctrónicos' where id_alternativa = 172")


def downgrade() -> None:
    """Rollback"""
    op.execute(
        "insert into cpat.preguntas values \
               (22,'Año de digitalización del proceso de cara a la institución',NULL,3,NULL,true,NULL,'soporte_electronico','16.1',0,'pa_tramite','2023-05-17 03:08:29.732389','2023-05-17 03:08:29.732389','date')"
    )
    op.execute("update cpat.preguntas set tipo_respuesta_render = 'select-option' where id_pregunta = 33")

    op.execute("update cpat.preguntas set tipo_respuesta_render = 'select-option-no-search' where id_pregunta = 30")

    op.execute("delete from cpat.alternativas where id_pregunta = 28 and labels = 'Ambos' ")

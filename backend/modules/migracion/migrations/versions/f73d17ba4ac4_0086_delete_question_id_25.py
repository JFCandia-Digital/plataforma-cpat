"""0086 delete question id 25

Revision ID: f73d17ba4ac4
Revises: 30ec19d74f78
Create Date: 2023-10-02 17:29:51.660370

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "f73d17ba4ac4"
down_revision = "30ec19d74f78"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # delete fk references
    op.execute("delete from cpat.respuestas where id_pregunta = 25;")
    # delete fk references
    op.execute("delete from cpat.alternativas where id_pregunta = 25;")
    # actually deletes the question
    op.execute("delete from cpat.preguntas  where id_pregunta = 25;")


def downgrade() -> None:
    op.execute("""
        INSERT INTO cpat.preguntas
        (id_pregunta, pregunta, tooltip_descripcion, id_tipo_respuesta, tipo_validacion, activo,	 id_pregunta_padre, seccion,		 etiqueta_pregunta, acciones,  aplicacion,  fecha_creacion, 				fecha_actualizacion,	 tipo_respuesta_render, secuencia, clonable)
        VALUES(25, 'Identifique el medio utilizado para la digitalización', '', 1, 'text', true,	 '23', 			'soporte_electronico', 	'17.2', 		'{}', 	   'pa_tramite', '2023-05-17 03:08:29.732', '2023-05-17 03:08:29.732','radio-button', 		132, 		false);
        """)

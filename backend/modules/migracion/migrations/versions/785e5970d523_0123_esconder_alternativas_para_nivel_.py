"""0123 esconder alternativas para nivel dig 0

Revision ID: 785e5970d523
Revises: 8a4454f346b5
Create Date: 2023-11-20 09:16:21.123868

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "785e5970d523"
down_revision = "8a4454f346b5"
branch_labels = None
depends_on = None


# Segun observaciones, Ocultar las opciones de “expediente electrónico” y “Expediente físico y electrónico”
# para cuando se marca el nivel 0 de digitalización en la pregunta 17 (Tipo de expediente), para los tipos
# de registro donde se muestra la pregunta.


def upgrade() -> None:
    op.execute(
        """
        UPDATE cpat.alternativas
        SET id_pregunta=23, labels='Nivel 1', institucion='', carga_hijo=false, id_siguiente_pregunta=NULL, descripcion='Cuenta con soporte electrónico que permite entregar sólo información, sin poder gestionar las etapas asociadas a su tramitación.', id_preguntas_hijas='[30,33,32,100,20,28,29,62]', acciones='{ "show" : { "alternativas" : [94,103,104], "preguntas": [30,32,33,100,28,29,62] }}', valor_defecto='', orden_alternativa=2
        WHERE id_alternativa=84;
        UPDATE cpat.alternativas
        SET id_pregunta=23, labels='Nivel 2', institucion='', carga_hijo=false, id_siguiente_pregunta=NULL, descripcion='Cuenta con soporte electrónico que permite descargar formularios, sin poder gestionar las etapas asociadas a su tramitación.', id_preguntas_hijas='[30,33,32,100,28,29,62]', acciones='{ "show" : { "alternativas" : [94,103,104] , "preguntas": [30,32,33,100,62] }}', valor_defecto='', orden_alternativa=3
        WHERE id_alternativa=85;
        UPDATE cpat.alternativas
        SET id_pregunta=23, labels='Nivel 3', institucion='', carga_hijo=false, id_siguiente_pregunta=NULL, descripcion='Cuenta con soporte electrónico que permite realizar una o más etapas de forma digital, manteniendo una de estas etapas en modalidad presencial.', id_preguntas_hijas='[27,33,30,32,100,28,29,62]', acciones='{ "show" : { "alternativas" : [94,103,104], "preguntas" : [27,30,32,33,100,62] }}', valor_defecto='', orden_alternativa=4
        WHERE id_alternativa=86;
        UPDATE cpat.alternativas
        SET id_pregunta=23, labels='Nivel 4', institucion='', carga_hijo=false, id_siguiente_pregunta=NULL, descripcion='Cuenta con soporte electrónico en las etapas que realiza su usuario(a) (persona), quien no debe realizar ninguna etapa de forma presencial.', id_preguntas_hijas='[27,33,25,26,30,32,100,28,29,62]', acciones='{ "show" : { "alternativas" : [94,98,103,104], "preguntas" : [27,30,32,33,100,62] }}', valor_defecto='', orden_alternativa=5
        WHERE id_alternativa=87;
        UPDATE cpat.alternativas
        SET id_pregunta=23, labels='Nivel 5', institucion='', carga_hijo=true, id_siguiente_pregunta=24, descripcion='Cuenta con soporte electrónico que permite realizar todas las etapas de forma digital.', id_preguntas_hijas='[27,33,24,26,30,32,100,28,29,62]', acciones='{ "show" : { "alternativas" : [94,98,103,104], "preguntas" : [27,30,32,33,100,62]  }}', valor_defecto='', orden_alternativa=6
        WHERE id_alternativa=88;
        """
    )


def downgrade() -> None:
    op.execute(
        """
        UPDATE cpat.alternativas
        SET id_pregunta=23, labels='Nivel 1', institucion='', carga_hijo=false, id_siguiente_pregunta=NULL, descripcion='Cuenta con soporte electrónico que permite entregar sólo información, sin poder gestionar las etapas asociadas a su tramitación.', id_preguntas_hijas='[30,33,32,100,20,28,29,62]', acciones='{ "show" : { "alternativas" :  [94], "preguntas": [30,32,33,100,28,29,62] }}', valor_defecto='', orden_alternativa=2
        WHERE id_alternativa=84;
        UPDATE cpat.alternativas
        SET id_pregunta=23, labels='Nivel 2', institucion='', carga_hijo=false, id_siguiente_pregunta=NULL, descripcion='Cuenta con soporte electrónico que permite descargar formularios, sin poder gestionar las etapas asociadas a su tramitación.', id_preguntas_hijas='[30,33,32,100,28,29,62]', acciones='{ "show" : { "alternativas" :  [94] , "preguntas": [30,32,33,100,62] }}', valor_defecto='', orden_alternativa=3
        WHERE id_alternativa=85;
        UPDATE cpat.alternativas
        SET id_pregunta=23, labels='Nivel 3', institucion='', carga_hijo=false, id_siguiente_pregunta=NULL, descripcion='Cuenta con soporte electrónico que permite realizar una o más etapas de forma digital, manteniendo una de estas etapas en modalidad presencial.', id_preguntas_hijas='[27,33,30,32,100,28,29,62]', acciones='{ "show" : { "alternativas" :  [94], "preguntas" : [27,30,32,33,100,62] }}', valor_defecto='', orden_alternativa=4
        WHERE id_alternativa=86;
        UPDATE cpat.alternativas
        SET id_pregunta=23, labels='Nivel 4', institucion='', carga_hijo=false, id_siguiente_pregunta=NULL, descripcion='Cuenta con soporte electrónico en las etapas que realiza su usuario(a) (persona), quien no debe realizar ninguna etapa de forma presencial.', id_preguntas_hijas='[27,33,25,26,30,32,100,28,29,62]', acciones='{ "show" : { "alternativas" :  [94,98], "preguntas" : [27,30,32,33,100,62] }}', valor_defecto='', orden_alternativa=5
        WHERE id_alternativa=87;
        UPDATE cpat.alternativas
        SET id_pregunta=23, labels='Nivel 5', institucion='', carga_hijo=true, id_siguiente_pregunta=24, descripcion='Cuenta con soporte electrónico que permite realizar todas las etapas de forma digital.', id_preguntas_hijas='[27,33,24,26,30,32,100,28,29,62]', acciones='{ "show" : { "alternativas" :  [94,98], "preguntas" : [27,30,32,33,100,62]  }}', valor_defecto='', orden_alternativa=6
        WHERE id_alternativa=88;
        """
    )

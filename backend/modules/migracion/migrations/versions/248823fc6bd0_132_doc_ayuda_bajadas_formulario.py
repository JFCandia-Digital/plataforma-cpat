"""132 doc_ayuda_bajadas_formulario

Revision ID: 248823fc6bd0
Revises: 5fd2bac1d222
Create Date: 2023-12-06 16:10:13.695231

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "248823fc6bd0"
down_revision = "5fd2bac1d222"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        UPDATE cpat.doc_ayuda SET "content" = '[{"id":"PA","nombre":"Procedimiento administrativo 1","descripcion":"Texto del procedimiento 1\n","name":"Procedimiento administrativo 1"},{"id":"PT","nombre":"Procedimiento administrativo 2","descripcion":"Asociado a funciones específicas de los órganos de la administración del Estado, derivadas del cumplimiento del mandato institucional propio de cada uno de ellos. Este subconjunto de procedimientos administrativos abarca aquello que es más representativo del quehacer de la institución de cara a sus usuarios","name":"Procedimiento administrativo 2"},{"id":"TR","nombre":"Otras tramitaciones","descripcion":"Todas las acciones necesarias para que una persona, tanto natural y/o jurídica, obtenga un producto entregado por una institución pública (bienes y/o servicios), el cual se genera una respuesta final para quien lo solicita."}]' WHERE id = 16
        """
    )

    op.execute(
        """
        INSERT INTO cpat.doc_ayuda (id, updated_by, title, "content", last_update, is_active, "section", "module") VALUES
        (18, 44444444, '', '[{"seccion": "Identificación", "contenido": "Esta sección permite conocer aspectos generales de cada tipo de registro (procedimiento administrativo y otras tramitaciones), como su nombre, descripción, área responsable, cómo inicia y finaliza, así como el tipo de función que cumple en la institución, delimitando su alcance."},
        {"seccion": "Marco normativo", "contenido": "Esta sección identifica el marco normativo y regulatorio que da origen al procedimiento administrativo y/o trámite a caracterizar, entendiendo que éstos se desprenden del mandato y funciones establecidas para cada institución."},
        {"seccion": "Usuarios(as)", "contenido": "Esta sección permite conocer aspectos claves para los(as) usuarios(as) que utilizan e interactúan con los procedimientos administrativos u otras tramitaciones, cómo si requiere pago, a quién está dirigido, o si se encuentra disponible de forma estacional. Esta sección se habilitará exclusivamente para 2 tipos de registros: a) procedimientos administrativos de función específica y b) otras tramitaciones."},
        {"seccion": "Soporte electrónico", "contenido": "Esta sección permite conocer el soporte electrónico que utiliza cada procedimiento administrativo y otras tramitaciones, el alcance de la digitalización, los canales de atención disponibles, así como el soporte utilizado por el expediente electrónico que almacena todo lo que acontece en el contexto de la tramitación"},
        {"seccion": "Identidad digital", "contenido":"Esta sección permite conocer las herramientas utilizadas para corroborar la identidad de los(as) solicitantes y quienes participan en la tramitación del procedimiento administrativo u otras tramitaciones, tales como el mecanismo de autenticación y la firma electrónica avanzada."},
        {"seccion": "Notificaciones", "contenido": "Esta sección permite conocer cómo se notifica a los(as) interesados(as) en el contexto de la tramitación del procedimiento administrativo u otras tramitaciones a caracterizar, así como también, las comunicaciones que se practican entre órganos de la administración y con los (as) interesados en este contexto."},
        {"seccion": "Datos y documentos", "contenido": "Esta sección permite conocer los datos, documentos y expedientes requeridos en el contexto de la tramitación del procedimiento administrativo u otras tramitaciones a caracterizar, y la forma en que éstos son intercambiados entre órganos de la Administración del Estado"},
        {"seccion": "Información adicional", "contenido": "Esta sección permite agregar de forma opcional información adicional, no contenida en las otras de preguntas de caracterización, relevante respecto al procedimiento administrativo y/o trámite caracterizado."}]',
        '2023-12-06 15:55:57.409', true, 'Secciones', 'Registro'
        )
        """
    )


def downgrade() -> None:
    op.execute("DELETE from cpat.doc_ayuda where id=18")

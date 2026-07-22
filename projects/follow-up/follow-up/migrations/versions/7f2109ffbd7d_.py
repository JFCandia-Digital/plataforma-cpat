"""empty message

Revision ID: 7f2109ffbd7d
Revises: c207fbcb89fa
Create Date: 2026-04-28 12:50:47.526326

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '7f2109ffbd7d'
down_revision = 'c207fbcb89fa'
branch_labels = None
depends_on = None


def upgrade():
    query = sa.text("""
        INSERT INTO public.otf (
            id, title, body, label, stage, law_id, updated_by, active, created_at, update_at
        ) VALUES (
            :id, :title, :body, :label, :stage, :law_id, :updated_by, :active, :created_at, :update_at
        )
    """)

    params = {
        "id": "04a1f40d-4241-4991-b71b-f6cd85ef6d53",
        "title": "titulo otf",
        "body": """<p>
    Con fecha {date}, la Red de Gobierno Digital perteneciente a la Secretaría de Gobierno Digital del Ministerio de Hacienda,
    informa su opinión técnica para la institución {institution}.
</p>
<p>
    De acuerdo a lo establecido en el Decreto Exento Nº 432 del Ministerio de Hacienda, en particular en el requisito técnico N°1
    de la Etapa 2 del Sistema de Transformación Digital: “La institución elabora un plan de transformación digital que aborde las brechas
    del diagnóstico prioritarias en materia de procedimientos administrativos y otras tramitaciones electrónicas, calidad web, gestión de datos,
    incorporando el enfoque integrado de gobierno basado en la integración de servicios, según los lineamientos de la Secretaría de Gobierno Digital.
    El plan deberá contar con la opinión técnica favorable de la Red de Expertos(as) en términos de completitud y coherencia, y ser aprobado
    por la jefatura de servicio mediante resolución”.
</p>
<p>
    Conforme a lo anterior, la Red de Gobierno Digital <b>emite su opinión técnica favorable al plan de transformación digital</b> presentado por la institución,
    habiendo corroborado que se cumplen los aspectos establecidos en el requisito técnico. En particular:
</p>
<ol class="number-list">
    <li>
        La institución ha elaborado un plan de transformación digital, el que abordó las brechas del diagnóstico prioritarias en materia
        de procedimientos administrativos y otras tramitaciones electrónicas, calidad web y gestión de datos.
    </li>
    <li>
        El plan de transformación digital incorporó el enfoque integrado de gobierno, basado en la integración de servicios y alineado con
        los lineamientos de la Secretaría de Gobierno Digital, en cuanto ha seleccionado las iniciativas del Portafolio de Iniciativas de la
        Secretaría de Gobierno Digital, las cuales están prediseñadas para superar la fragmentación institucional, la duplicidad de plataformas
        y servicios tecnológicos, así como de silos de datos e información, en las dimensiones evaluadas.
    </li>
    <li>
        El plan de transformación digital se encuentra completo, según los lineamientos de la Secretaría de Gobierno Digital. En particular:
        <ol>
            <li>
                El plan de transformación digital incluyó el mínimo de iniciativas establecido por la Secretaría de Gobierno Digital, para la dimensión
                de procedimientos administrativos y tramitaciones electrónicas, calidad web y gestión de datos.
            </li>
            <li>
                Las iniciativas que forman parte del plan de transformación digital incluyeron las actividades, hitos e indicadores que abordan
                las brechas del diagnóstico.
            </li>
            <li>
                El plan de transformación digital se diseñó con un horizonte de trabajo de al menos 3 años (2026, 2027, 2028).
            </li>
            <li>
                El plan de transformación digital consideró los contenidos mínimos: objetivo general, descripción de las principales brechas prioritarias
                detectadas en el diagnóstico, iniciativas de transformación digital alineadas con el proceso de Evaluación de Proyectos de Tecnologías
                de la Información - EVALTIC, detallando su objetivo, área responsable, estimación de costo, recursos, bienes y servicios necesarios para
                su implementación, y cronograma de actividades, hitos e indicadores.
            </li>
        </ol>
    </li>
    <li>
        El plan de transformación digital es coherente, según los lineamientos de la Secretaría de Gobierno Digital. En particular:
        <ol>
            <li>
                Abordó las brechas identificadas en el diagnóstico institucional efectuado en la Etapa 1.
            </li>
            <li>
                Incorporó el enfoque integrado de gobierno basado en la integración de servicios,
                según los lineamientos de la Secretaría de Gobierno Digital.
            </li>
        </ol>
    </li>
</ol>
<p>
    Se informa que la presente opinión técnica favorable sólo se refiere a aquellos puntos expresamente establecidos en el Decreto Exento Nº 432,
    antes citado. Por lo tanto, no incluye ni implícita ni explícitamente un análisis ni validación jurídica del cumplimiento de las leyes,
    reglamentos y demás normas administrativas que pudiesen ser aplicables.
</p>""",
        "label": "E1",
        "stage": 1,
        "law_id": "dc5cd80e-5938-4f9c-9234-b6a41abe1cbd",
        "updated_by": "fdd60a24-a80c-405f-b5ba-ff3450810b9c",
        "active": True,
        "created_at": "2026-04-28 13:20:24",
        "update_at": "2026-04-28 14:05:58"
    }

    op.execute(query.bindparams(**params))

def downgrade():
    op.execute("DELETE FROM public.otf WHERE id = '04a1f40d-4241-4991-b71b-f6cd85ef6d53'")
"""empty message

Revision ID: 553eb27292ae
Revises: fbfa49d838ea
Create Date: 2026-02-17 10:56:34.672303

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '553eb27292ae'
down_revision = 'fbfa49d838ea'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
        UPDATE public.question
        SET uploap_template = 'resolución_planTD'
        WHERE text='Resolución que aprueba el Plan de Transformación Digital, formalizado por la jefatura de Servicio durante 2025.';

        UPDATE public.question
        SET uploap_template = 'MV_elaboracionplanTD_SERVIU'
        WHERE text='Medio de verificación que respalda la participación de los SERVIUs en la elaboración del Plan de Transformación Digital, elaborado por la Subsecretaría de Vivienda, el cuál incluye a los 16 SERVIUs';

        UPDATE public.question
        SET uploap_template = 'OTF_planTD'
        WHERE text='Opinión técnica favorable sobre la completitud y coherencia del Plan de Transformación Digital.';

        UPDATE public.question
        SET uploap_template = 'acta_difusión_plan'
        WHERE text='Medio de verificación que da cuenta de la difusión del documento Plan de Transformación Digital entre el personal de planta, contrata, honorarios y regidos por el Código del Trabajo de la institución.';

        UPDATE public.question
        SET uploap_template = 'plan_transformacion_digital'
        WHERE text='Plan de Transformación Digital con los contenidos mínimos establecidos en el requisito técnico, informados en la plataforma de reporte dispuesta por la Red de Gobierno Digital';

        UPDATE public.question
        SET uploap_template = 'OTF_diagnosticos'
        WHERE text='Opinión técnica favorable sobre la completitud, medio de envío y oportunidad del diagnóstico institucional de brechas en transformación digital';

        UPDATE public.question
        SET uploap_template = 'visacion_sitioweb'
        WHERE text='Respaldo de la visación de la Jefatura de servicio del diagnóstico del sitio web institucional principal';

        UPDATE public.question
        SET uploap_template = 'participacion_calidadweb'
        WHERE text='Respaldo de la participación en la aplicación del instrumento de calidad web en el sitio web institucional principal';

        UPDATE public.question
        SET uploap_template = 'aplicación_calidadweb'
        WHERE text='Certificado de aplicación del instrumento "Pauta de evaluación de sitio web y servicios digitales"';

        UPDATE public.question
        SET uploap_template = 'participacion_MGDE'
        WHERE text='Respaldo de la participación en la aplicación del instrumento MGDE';

        UPDATE public.question
        SET uploap_template = 'aplicación_MGDE'
        WHERE text='Certificado de aplicación del instrumento "Marco de Referencia de Gestión de Datos del Estado (MGDE)"';

        UPDATE public.question
        SET uploap_template = 'aplicación_CPAT'
        WHERE text='Certificado de aplicación del instrumento "Catálogo de Procedimientos Administrativos y Tramitaciones (CPAT)"';

        UPDATE public.question
        SET uploap_template = 'reporte_consolidado_CPAT'
        WHERE text='Reporte consolidado del instrumento "Catálogo de Procedimientos Administrativos y Tramitaciones (CPAT)"';

        UPDATE public.question
        SET uploap_template = 'OTF_sitioweb'
        WHERE text='Opinión técnica favorable sobre la selección del sitio web institucional principal y el servicio digital más demandado';

        UPDATE public.question
        SET uploap_template = 'diagnostico_serviciodigital_SERVIU'
        WHERE text='Diagnóstico institucional instrumento "Pauta de evaluación de sitios web y servicios digitales" en el servicio digital de los Servicios de Vivienda y Urbanización';

        UPDATE public.question
        SET uploap_template = 'diagnostico_serviciodigital'
        WHERE text='Diagnóstico institucional instrumento "Pauta de evaluación de sitios web y servicios digitales" en el servicio digital';

        UPDATE public.question
        SET uploap_template = 'diagnostico_sitioweb'
        WHERE text='Diagnóstico institucional instrumento "Pauta de evaluación de sitios web y servicios digitales" en el sitio web';

        UPDATE public.question
        SET uploap_template = 'diagnostico_MGDE'
        WHERE text='Diagnóstico institucional instrumento "Marco de Referencia de Gestión de Datos del Estado (MGDE)"';

        UPDATE public.question
        SET uploap_template = 'diagnostico_CPAT'
        WHERE text='Diagnóstico institucional instrumento "Catálogo de Procedimientos Administrativos y Tramitaciones (CPAT)"';

        UPDATE public.question
        SET uploap_template = 'Resolucion_comite'
        WHERE text= 'Resolución que formaliza el Comité de Calidad de Servicio, Experiencia Usuaria y Transformación Digital (CS, EU y TD)';
        """)


def downgrade():
    pass
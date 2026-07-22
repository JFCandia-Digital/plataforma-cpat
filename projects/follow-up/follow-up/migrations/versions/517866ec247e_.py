"""empty message

Revision ID: 517866ec247e
Revises: 7f2109ffbd7d
Create Date: 2026-04-30 11:44:33.526767

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '517866ec247e'
down_revision = '7f2109ffbd7d'
branch_labels = None
depends_on = None


def upgrade():
    updates = [
        ('Resolución que formaliza el Comité de Calidad de Servicio, Experiencia Usuaria y Transformación Digital (CS, EU y TD)', "Resolucion_comite"),
        ('Diagnóstico institucional instrumento "Catálogo de Procedimientos Administrativos y Tramitaciones (CPAT)"', "diagnostico_CPAT"),
        ('Diagnóstico institucional instrumento "Marco de Referencia de Gestión de Datos del Estado (MGDE)"', "diagnostico_MGDE"),
        ('Diagnóstico institucional instrumento "Pauta de evaluación de sitios web y servicios digitales" en el sitio web', "diagnostico_sitioweb"),
        ('Diagnóstico institucional instrumento "Pauta de evaluación de sitios web y servicios digitales" en el servicio digital', "diagnostico_serviciodigital"),
        ('Diagnóstico institucional instrumento "Pauta de evaluación de sitios web y servicios digitales" en el servicio digital de los Servicios de Vivienda y Urbanización', "diagnostico_serviciodigital_SERVIU"),
        ("Opinión técnica favorable sobre la selección del sitio web institucional principal y el servicio digital más demandado", "Electocodigo_OTF_calidadweb"),
        ('Reporte consolidado del instrumento "Catálogo de Procedimientos Administrativos y Tramitaciones (CPAT)"', "reporte_consolidado_CPAT"),
        ('Certificado de aplicación del instrumento "Catálogo de Procedimientos Administrativos y Tramitaciones (CPAT)"', "aplicación_CPAT"),
        ('Certificado de aplicación del instrumento "Marco de Referencia de Gestión de Datos del Estado (MGDE)"', "aplicación_MGDE"),
        ('Respaldo de la participación en la aplicación del instrumento MGDE', "participacion_MGDE"),
        ('Certificado de aplicación del instrumento "Pauta de evaluación de sitio web y servicios digitales"', "aplicación_calidadweb"),
        ("Respaldo de la participación en la aplicación del instrumento de calidad web en el sitio web institucional principal", "participacion_calidadweb"),
        ("Respaldo de la visación de la Jefatura de servicio del diagnóstico del sitio web institucional principal", "visacion_sitioweb"),
        ("Opinión técnica favorable sobre la completitud, medio de envío y oportunidad del diagnóstico institucional de brechas en transformación digital", "OTF_diagnosticos"),
        ("Plan de Transformación Digital con los contenidos mínimos establecidos en el requisito técnico, informados en la plataforma de reporte dispuesta por la Red de Gobierno Digital", "plan_transformacion_digital"),
        ("Medio de verificación que da cuenta de la difusión del documento Plan de Transformación Digital entre el personal de planta, contrata, honorarios y regidos por el Código del Trabajo de la institución.", "acta_difusión_plan"),
        ("Opinión técnica favorable sobre la completitud y coherencia del Plan de Transformación Digital.", "OTF_planTD"),
        ("Medio de verificación que respalda la participación de los SERVIUs en la elaboración del Plan de Transformación Digital, elaborado por la Subsecretaría de Vivienda, el cuál incluye a los 16 SERVIUs", "MV_elaboracionplanTD_SERVIU"),
        ("Resolución que aprueba el Plan de Transformación Digital, formalizado por la jefatura de Servicio durante 2025", "resolución_planTD")
    ]

    for question_text, template_name in updates:
        op.execute(
            sa.text("UPDATE public.question SET uploap_template = :template WHERE text = :text and type = :type")
            .bindparams(template=template_name, text=question_text, type='File_uploap')
        )

def downgrade():
    pass
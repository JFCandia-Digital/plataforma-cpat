"""0099 se modifica notificaciones automaticas

Revision ID: 412f4d8dbb3a
Revises: 1e5c744618bc
Create Date: 2023-10-13 15:08:33.997942

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '412f4d8dbb3a'
down_revision = '1e5c744618bc'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # alter 'body' column of 'notificaciones_automaticas from varchar(1200) to text
    op.alter_column('notificaciones_automaticas', 'body', type_=sa.Text, schema='cpat')

    # Delete all records from 'notificaciones_automaticas' table
    op.execute('DELETE FROM cpat.notificaciones_automaticas WHERE id is not null')

    # Reset autoincrement id of 'notificaciones_automaticas' table
    op.execute('ALTER SEQUENCE cpat.notificaciones_automaticas_id_seq RESTART WITH 1')

    # insert new records into 'notificaciones_automaticas' table
    op.execute("""
        INSERT INTO cpat.notificaciones_automaticas (subject,body,from_id,template_id,created_date,send_date,updated_by,updated_date,is_active) VALUES
            ('Creación de perfil en plataforma Catálogo de Procedimientos Administrativos y Trámites (CPAT)','Estimado/a {perfil}

            Junto con saludar, te informamos que se te ha asignado el perfil {nombre del perfil} en la plataforma del Catálogo de Procedimientos Administrativos y Trámites (CPAT). Ahora puede ingresar con tu ClaveÚnica a CPAT a colaborar en la actualización constante de la nómina oficial de procedimientos administrativos y támites de tu institución. 

            Esto contribuirá significativamente a la consolidación de un instrumento que permita contar con la información de los procedimientos administrativos y trámite de más de 700 órganos de la admisnitración del Estado, permitiendo configurar el ecosistema de servicios compartidos del gobierno digital y ser una pieza clave en la implementación de la Ley de Transformación Digital del Estado (N°21.180) en el marco de la instalación de una transformación digital de nuestra administración pública.

            Te invitamos a ser parte de los miles de funcionarios públicos que son informantes y colaboradores de CPAT.',NULL,2,'2023-08-18T10:54:32.243475-04:00','2023-09-10',1,'2023-08-18T10:54:32.243475-04:00',true),
            ('Eliminación de perfil en plataforma Catálogo de Procedimientos Administrativos y Trámites (CPAT)','A definir ....',NULL,2,'2023-08-18T10:54:32.243475-04:00','2023-09-10',1,'2023-08-18T10:54:32.243475-04:00',true),
            ('Período de actualización {mes} del Catálogo de Procedimientos Administrativos y Trámites (CPAT)','A definir pendiente',NULL,2,'2023-08-18T10:54:32.243475-04:00','2023-09-10',1,'2023-08-18T10:54:32.243475-04:00',true),
            ('Solicitud de formalización de nómina de procedimientos administrativos y trámites (CPAT)','A definir',NULL,2,'2023-08-18T10:54:32.243475-04:00','2023-09-10',1,'2023-08-18T10:54:32.243475-04:00',true),
            ('Solicitud de formalización de nómina de procedimientos administrativos y trámites (CPAT)','A definir',NULL,2,'2023-08-18T10:54:32.243475-04:00','2023-09-10',1,'2023-08-18T10:54:32.243475-04:00',true),
            ('Solicitud de formalización de nómina de procedimientos administrativos y trámites (CPAT)','A definir',NULL,2,'2023-08-18T10:54:32.243475-04:00','2023-09-10',1,'2023-08-18T10:54:32.243475-04:00',true),
            ('Rechazo de solicitud de formalización de nómina de procedimientos administrativos y trámites (CPAT)','A definir',NULL,2,'2023-08-18T10:54:32.243475-04:00','2023-09-10',1,'2023-08-18T10:54:32.243475-04:00',true),
            ('{Institución} envía período de actualización {mes}','A definir',NULL,2,'2023-08-18T10:54:32.243475-04:00','2023-09-10',1,'2023-08-18T10:54:32.243475-04:00',true);
    """)



def downgrade() -> None:
    op.alter_column('notificaciones_automaticas', 'body', type_=sa.String(1200), schema='cpat')

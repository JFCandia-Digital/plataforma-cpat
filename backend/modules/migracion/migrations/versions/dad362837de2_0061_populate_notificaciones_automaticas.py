"""0061 populate notificaciones_automaticas

Revision ID: dad362837de2
Revises: 80f93cf8cebb
Create Date: 2023-08-29 00:59:39.111690

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'dad362837de2'
down_revision = '80f93cf8cebb'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # alter field 'body' in table 'notificaciones_automaticas' of 'cpat' scheme to be 1200 character long
    op.alter_column('notificaciones_automaticas', 'body', type_=sa.String(1200), schema='cpat')

    # 1
    op.execute(
        """INSERT INTO cpat.notificaciones_automaticas (subject,body,from_id,template_id,created_date,send_date,updated_by,updated_date,is_active) VALUES
         ('Creación de perfil en plataforma Catálogo de Procedimientos Administrativos y Trámites (CPAT)','Estimado/a {perfil}

         Te informamos que se te ha asignado el perfil {nombre del perfil} en la plataforma del Catálogo de Procedimientos Administrativos y Trámites (CPAT). Ahora puede ingresar con tu ClaveÚnica
         a CPAT a colaborar en la actualización constante de la nÃ®mina oficial de procedimientos administrativos y támites de tu institución.

         Esto contribuirá significativamente a la consolidación de un instrumento que permita contar con la información de los procedimientos administrativos y trámite de más de 700 órganos de la administración
         del Estado, permitiendo configurar el ecosistema de servicios compartidos del gobierno digital y ser una pieza clave en la implementación de la Ley de Transformación Digital del Estado (N°21.180) en el marco de la inst
         alación de una transformación digital de nuestra administración pÃ±blica.
         Te invitamos a ser parte de los miles de funcionarios públicos que son informantes y colaboradores de CPAT.',NULL,2,'2023-08-18T10:54:32.243475-04:00','2023-09-10',1,'2023-08-18T10:54:32.243475-04:00',true);
         """
    )
    # 2
    op.execute(
        """INSERT INTO cpat.notificaciones_automaticas (subject,body,from_id,template_id,created_date,send_date,updated_by,updated_date,is_active) VALUES
         ('Solicitud de formalización de nÃ®mina de procedimientos administrativos y trámites (CPAT)','A definir',NULL,2,'2023-08-18T10:54:32.243475-04:00','2023-09-10',1,'2023-08-18T10:54:32.243475-04:00',true);
         """
    )
    # 3
    op.execute(
        """INSERT INTO cpat.notificaciones_automaticas (subject,body,from_id,template_id,created_date,send_date,updated_by,updated_date,is_active) VALUES
         ('Solicitud de formalización de nÃ®mina de procedimientos administrativos y trámites (CPAT)','A definir',NULL,2,'2023-08-18T10:54:32.243475-04:00','2023-09-10',1,'2023-08-18T10:54:32.243475-04:00',true);
         """
    )
    # 4
    op.execute(
        """INSERT INTO cpat.notificaciones_automaticas (subject,body,from_id,template_id,created_date,send_date,updated_by,updated_date,is_active) VALUES
         ('Solicitud de formalización de nÃ®mina de procedimientos administrativos y trámites (CPAT)','A definir',NULL,2,'2023-08-18T10:54:32.243475-04:00','2023-09-10',1,'2023-08-18T10:54:32.243475-04:00',true);
         """
    )
    # 5
    op.execute(
        """INSERT INTO cpat.notificaciones_automaticas (subject,body,from_id,template_id,created_date,send_date,updated_by,updated_date,is_active) VALUES
        ('Rechazo de solicitud de formalización de nómina de procedimientos administrativos y trámites (CPAT)','A definir',NULL,2,'2023-08-18T10:54:32.243475-04:00','2023-09-10',1,'2023-08-18T10:54:32.243475-04:00',true);
         """
    )
    # 6
    op.execute(
        """INSERT INTO cpat.notificaciones_automaticas (subject,body,from_id,template_id,created_date,send_date,updated_by,updated_date,is_active) VALUES
        ('{Institucion} envía período de actualización {mes}','A definir',NULL,2,'2023-08-18T10:54:32.243475-04:00','2023-09-10',1,'2023-08-18T10:54:32:32.243475-04:00',true);
        """
    )
    # 7
    op.execute(
        """INSERT INTO cpat.notificaciones_automaticas (subject,body,from_id,template_id,created_date,send_date,updated_by,updated_date,is_active) VALUES
        ('Eliminación de perfil en plataforma Catálogo de Procedimientos Administrativos y Trámites (CPAT)','A definir',NULL,2,'2023-08-18T10:54:32.243475-04:00','2023-09-10',1,'2023-08-18T10:54:32.243475-04:00',true);
        """
    )
    # 8
    op.execute(
        """INSERT INTO cpat.notificaciones_automaticas (subject,body,from_id,template_id,created_date,send_date,updated_by,updated_date,is_active) VALUES
        ('Período de actualización {mes} del Catálogo de Procedimientos Administrativos y Trámites (CPAT)','A definir',NULL,2,'2023-08-18T10:54:32.243475-04:00','2023-09-10',1,'2023-08-18T10:54:32.243475-04:00',true);
        """
    )
    



def downgrade() -> None:
    # revert 'body' column of 'cpat' schemec to its original size
    op.alter_column('notificaciones_automaticas', 'body', type_=sa.String(length=500), schema='cpat')

    # delete rows of 'notificaciones_automaticas' table
    op.execute('DELETE FROM cpat.notificaciones_automaticas')

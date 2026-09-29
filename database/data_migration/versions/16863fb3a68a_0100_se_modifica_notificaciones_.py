"""0100 se modifica notificaciones automaticas

Revision ID: 16863fb3a68a
Revises: 412f4d8dbb3a
Create Date: 2023-10-13 15:48:25.387878

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '16863fb3a68a'
down_revision = '412f4d8dbb3a'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # modificar campo 'body' de la tabla 'notificaciones_automaticas' del registro con ID 1
    op.execute("""
               UPDATE cpat.notificaciones_automaticas
                SET body = 'Estimado/a {perfil},

                    Junto con saludar, te informamos que se te ha asignado el perfil {perfil} en la plataforma del Catálogo de Procedimientos Administrativos y Trámites (CPAT). Ahora puede ingresar con tu ClaveÚnica a CPAT a colaborar en la actualización constante de la nómina oficial de procedimientos administrativos y támites de tu institución. 

                    Esto contribuirá significativamente a la consolidación de un instrumento que permita contar con la información de los procedimientos administrativos y trámite de más de 700 órganos de la admisnitración del Estado, permitiendo configurar el ecosistema de servicios compartidos del gobierno digital y ser una pieza clave en la implementación de la Ley de Transformación Digital del Estado (N°21.180) en el marco de la instalación de una transformación digital de nuestra administración pública.

                    Te invitamos a ser parte de los miles de funcionarios públicos que son informantes y colaboradores de CPAT.'
               WHERE id = 1
	
               """)




def downgrade() -> None:
    pass

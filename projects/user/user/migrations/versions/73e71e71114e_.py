"""empty message

Revision ID: 73e71e71114e
Revises: aa1cb903bf05
Create Date: 2025-06-02 10:30:52.861402

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '73e71e71114e'
down_revision = 'aa1cb903bf05'
branch_labels = None
depends_on = None



def upgrade():
    conn = op.get_bind()
    conn.execute(sa.text("""
        INSERT INTO automatic_notifications (
            id, subject, body, from_id, template_id, created_at, send_date,
            updated_by, update_at, active, profile_destination, deleted_at
        ) VALUES
            (
                2,
                'Eliminación de usuario',
                $$<p><span style="color: rgb(0, 0, 0);">Estimado/a,</span></p><p><br></p>
                <p><span style="color: rgb(0, 0, 0);">Informamos que tu perfil ha sido eliminado de la plataforma de Seguimiento, disponible en el sitio </span>
                <a href="https://seguimiento.devel.digital.gob.cl/" rel="noopener noreferrer" target="_blank" style="color: rgb(17, 85, 204);">
                https://cpat.gob.cl/.</a>
                <span style="color: rgb(0, 0, 0);"> Si tienes dudas con esta acción, recomendamos ponerte en contacto con el Coordinador(a) de Transformación Digital de la institución a la que perteneces.</span></p>$$,
                NULL, NULL,
                '2023-08-18T10:54:32.243475-04:00',
                NULL,
                1,
                '2023-08-18T10:54:32.243475-04:00',
                true,
                NULL,
                NULL
            ),
            (
                1,
                'Creación de nuevo usuario',
                $$<p><span style="color: rgb(0, 0, 0);">Estimado/a,</span></p><p><br></p>
                <p><span style="color: rgb(0, 0, 0);">Le informamos que se ha creado un nuevo usuario: {nombre} con cargo: {cargo}.</span></p>
                <p><br></p><p><span style="color: rgb(0, 0, 0);">Para acceder a esta plataforma, visita el sitio </span>
                <a href="https://seguimiento.devel.digital.gob.cl/" rel="noopener noreferrer" target="_blank" style="color: rgb(17, 85, 204);">
                https://seguimiento.devel.digital.gob.cl/</a>
                <span style="color: rgb(0, 0, 0);">, al que podrás ingresar con tu ClaveÚnica. Te invitamos a ser parte de los cientos de funcionarios públicos que son informantes y colaboradores del CPAT.</span></p>$$,
                NULL, NULL,
                '2023-08-18T10:54:32.243475-04:00',
                NULL,
                1,
                '2023-08-18T10:54:32.243475-04:00',
                true,
                NULL,
                NULL
            )
        ON CONFLICT (id) DO NOTHING;
    """))



def downgrade():
    pass

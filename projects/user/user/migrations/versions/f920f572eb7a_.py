"""empty message

Revision ID: f920f572eb7a
Revises: 10ed3da55a7b
Create Date: 2025-06-04 13:48:57.998845

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'f920f572eb7a'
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
                $$<p><span style="color: rgb(0, 0, 0);">Estimado/a {name}:</span></p><p></p>
                <p><span style="color: rgb(0, 0, 0);">Te informamos que tu {assignment_type} <b>{assignment_name}</b> ha sido eliminado de la institución <b>{institution}</b> en la plataforma de seguimiento, disponible en el sitio </span>
                <a href="https://seguimiento.devel.digital.gob.cl/" rel="noopener noreferrer" target="_blank" style="color: rgb(17, 85, 204);">https://seguimiento.devel.digital.gob.cl/.</a>
                <span style="color: rgb(0, 0, 0);"><br>Si tienes dudas respecto a esta acción, te recomendamos ponerte en contacto con el/la Coordinador(a) de Transformación Digital de la institución a la que perteneces.</span></p>$$,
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
                $$<p><span style="color: rgb(0, 0, 0);"><b>Estimado/a {name}:</b></span></p><p><br></p>
                <p><span style="color: rgb(0, 0, 0);">Le informamos que se le ha asignado un nuevo {assignment_type}: <b>{assignment_name}</b>, en la institución <b>{institution}</b>.<br></span></p>
                <p></p><p><span style="color: rgb(0, 0, 0);">Para acceder a esta plataforma, visita el sitio </span>
                <a href="https://seguimiento.devel.digital.gob.cl/" rel="noopener noreferrer" target="_blank" style="color: rgb(17, 85, 204);">
                https://seguimiento.devel.digital.gob.cl/</a>
                <span style="color: rgb(0, 0, 0);">, al que podrás ingresar con tu ClaveÚnica. <br> Le invitamos a ser parte de los cientos de funcionarios públicos que son informantes y colaboradores de Seguimiento.</span></p>$$,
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
                3,
                'Creación de nuevo periodo',
                $$<p><span style="color: rgb(0, 0, 0);"><b>Estimado/a,</b></span></p><p><br></p>
                <p><span style="color: rgb(0, 0, 0);">Le informamos que se ha creado el perido <b>{period_name}</b> con la siguiente descripción: {description}.<br>Estará disponible desde <b>{date_ini}</b> hasta <b>{date_end}</b>.<br></span></p>
                <p></p><p><span style="color: rgb(0, 0, 0);">Para acceder a esta plataforma, visita el sitio </span>
                <a href="https://seguimiento.devel.digital.gob.cl/" rel="noopener noreferrer" target="_blank" style="color: rgb(17, 85, 204);">
                https://seguimiento.devel.digital.gob.cl/</a>
                <span style="color: rgb(0, 0, 0);">, al que podrás ingresar con tu ClaveÚnica. <br> Le invitamos a ser parte de los cientos de funcionarios públicos que son informantes y colaboradores de Seguimiento.</span></p>$$,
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
                4,
                'Cierre de periodo',
                $$<p><span style="color: rgb(0, 0, 0);"><b>Estimado/a,</b></span></p><p><br></p>
                <p><span style="color: rgb(0, 0, 0);">Le informamos que el periodo <b>{period_name}</b> ha finalizado.<br></span></p>
                <p></p><p><span style="color: rgb(0, 0, 0);">Para acceder a esta plataforma, visita el sitio </span>
                <a href="https://seguimiento.devel.digital.gob.cl/" rel="noopener noreferrer" target="_blank" style="color: rgb(17, 85, 204);">
                https://seguimiento.devel.digital.gob.cl/</a>
                <span style="color: rgb(0, 0, 0);">, al que podrás ingresar con tu ClaveÚnica. <br> Le invitamos a ser parte de los cientos de funcionarios públicos que son informantes y colaboradores de Seguimiento.</span></p>$$,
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

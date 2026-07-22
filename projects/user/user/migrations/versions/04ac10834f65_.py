"""empty message

Revision ID: 04ac10834f65
Revises: 7bb207ce27d1
Create Date: 2025-06-18 11:35:19.351891

"""
from alembic import op
from sqlalchemy.sql import text


# revision identifiers, used by Alembic.
revision = '04ac10834f65'
down_revision = '7bb207ce27d1'
branch_labels = None
depends_on = None


def upgrade():
    conn = op.get_bind()

    conn.execute(text("""
        DELETE FROM automatic_notifications
        WHERE label IN (
            'cierre_periodo',
            'crear_periodo',
            'eliminar_usuario',
            'crear_usuario'
        )
    """))
    notifications = [
        {
            "subject": "Cierre de periodo",
            "label": "cierre_periodo",
            "body": """<p><span style="color: rgb(0, 0, 0);"><b>Estimado/a,</b></span></p><p><br></p>
    <p><span style="color: rgb(0, 0, 0);">Le informamos que el periodo <b>{period_name}</b> ha finalizado hoy <b>{date}</b> a las <b>{hours} hrs</b>.</span></p>
    <p><span style="color: rgb(0, 0, 0);">Para acceder a esta plataforma, visita el sitio </span>
    <a href="{url}" rel="noopener noreferrer" target="_blank" style="color: rgb(17, 85, 204);">{url}</a>
    <span style="color: rgb(0, 0, 0);">, al que podrás ingresar con tu ClaveÚnica. <br> Le invitamos a ser parte de los cientos de funcionarios públicos que son informantes y colaboradores de Seguimiento.</span></p>"""
        },
        {
            "subject": "Creación de nuevo periodo",
            "label": "crear_periodo",
            "body": """<p><span style="color: rgb(0, 0, 0);"><b>Estimado/a,</b></span></p><p><br></p>
    <p><span style="color: rgb(0, 0, 0);">Le informamos que se ha creado el perido <b>{period_name}</b> con la siguiente descripción: {description}.<br>Estará disponible desde <b>{date_ini}</b> hasta <b>{date_end}</b>.</span></p>
    <p><span style="color: rgb(0, 0, 0);">Para acceder a esta plataforma, visita el sitio </span>
    <a href="{url}" rel="noopener noreferrer" target="_blank" style="color: rgb(17, 85, 204);">{url}</a>
    <span style="color: rgb(0, 0, 0);">, al que podrás ingresar con tu ClaveÚnica. <br> Le invitamos a ser parte de los cientos de funcionarios públicos que son informantes y colaboradores de Seguimiento.</span></p>"""
        },
        {
            "subject": "Eliminación de usuario",
            "label": "eliminar_usuario",
            "body": """<p><span style="color: rgb(0, 0, 0);">Estimado/a {name}:</span></p>
    <p><span style="color: rgb(0, 0, 0);">Te informamos que tu <b>{text}</b> ha sido eliminado de la plataforma de seguimiento, disponible en el sitio </span>
    <a href="{url}" rel="noopener noreferrer" target="_blank" style="color: rgb(17, 85, 204);">{url}</a>.
    <span style="color: rgb(0, 0, 0);"><br>Si tienes dudas respecto a esta acción, te recomendamos ponerte en contacto con el/la Coordinador(a) de Transformación Digital de la institución a la que perteneces.</span></p>"""
        },
        {
            "subject": "Creación de nuevo usuario",
            "label": "crear_usuario",
            "body": """<p><span style="color: rgb(0, 0, 0);"><b>Estimado/a {name}:</b></span></p><p><br></p>
    <p><span style="color: rgb(0, 0, 0);">Le informamos que se le ha asignado un nuevo Rol: <b>{assignment_name}</b>, en la institución <b>{institution}</b>.</span></p>
    <p><span style="color: rgb(0, 0, 0);">Para acceder a esta plataforma, visita el sitio </span>
    <a href="{url}" rel="noopener noreferrer" target="_blank" style="color: rgb(17, 85, 204);">{url}</a>
    <span style="color: rgb(0, 0, 0);">, al que podrás ingresar con tu ClaveÚnica. <br> Le invitamos a ser parte de los cientos de funcionarios públicos que son informantes y colaboradores de Seguimiento.</span></p>"""
        }
    ]

    for notif in notifications:
        conn.execute(text("""
                INSERT INTO automatic_notifications (subject, label, body, updated_by)
                VALUES (:subject, :label, :body, :updated_by)
            """), {
            "subject": notif["subject"],
            "label": notif["label"],
            "body": notif["body"],
            "updated_by": "fdd60a24-a80c-405f-b5ba-ff3450810b9c"
        })


def downgrade():
    pass

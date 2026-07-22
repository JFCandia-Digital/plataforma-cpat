"""empty message

Revision ID: 9fc2cdef3381
Revises: 2893048e47df
Create Date: 2025-07-08 10:54:00.739145

"""
from alembic import op
import sqlalchemy as sa
from textwrap import dedent


# revision identifiers, used by Alembic.
revision = '9fc2cdef3381'
down_revision = '2893048e47df'
branch_labels = None
depends_on = None


def upgrade():
    conn = op.get_bind()

    updates = [
        {
            "label": "crear_usuario",
            "subject": "Sistema de Transformación Digital (PMG-MEI 2025): creación de perfil en plataforma",
            "body": dedent("""\
                <p>
                  <span style="background-color: rgb(255, 255, 255); color: rgb(77, 77, 77);">
                    Estimado/a {name}:
                  </span>
                </p>
                <p>
                  <span style="background-color: rgb(255, 255, 255); color: rgb(77, 77, 77);">
                    Te damos la bienvenida a la plataforma de reporte del Sistema de Transformación Digital (PMG-MEI 2025). Para acceder a esta plataforma,
                    te hemos creado el perfil de {assignment_name}, en la institución {institution}.
                  </span>
                </p>
                <p>
                  <span style="background-color: rgb(255, 255, 255); color: rgb(77, 77, 77);">
                    Para ingresar visita el sitio 
                  </span>
                  <a href="{url}" rel="noopener noreferrer" target="_blank" style="background-color: rgb(255, 255, 255); color: rgb(77, 77, 77);">
                    {url}
                  </a>
                  <span style="background-color: rgb(255, 255, 255); color: rgb(77, 77, 77);">
                    , al que podrás ingresar con tu ClaveÚnica.
                  </span>
                </p>
            """)
        },
        {
            "label": "cierre_periodo",
            "subject": "Sistema de Transformación Digital (PMG-MEI 2025): cierre del proceso",
            "body": dedent("""\
                <p><span style="color: rgb(77, 77, 77);">Estimado/a {name}:</span></p>
                <p><span style="color: rgb(77, 77, 77);">
                    Te informamos que la institución {institution} ha finalizado la actualización de información en la plataforma del Sistema de Transformación Digital (PMG-MEI 2025),
                    con fecha {date} a las {hours} hrs. Recuerda que con esta acción se informa el avance de tu institución a la Secretaría de Gobierno Digital y no podrás continuar editando la información hasta un nuevo periodo de actualización.
                </span></p>
            """)
        },
        {
            "label": "crear_periodo",
            "subject": "Creación de nuevo periodo",
            "body": dedent("""\
                <p><span style="color: rgb(0, 0, 0);"><b>Estimado/a,</b></span></p>
                <p><br></p>
                <p><span style="color: rgb(0, 0, 0);">
                    Le informamos que se ha creado el perido <b>{period_name}</b> con la siguiente descripción: {description}.<br>
                    Estará disponible desde <b>{date_ini}</b> hasta <b>{date_end}</b>.
                </span></p>
                <p><span style="color: rgb(0, 0, 0);">Para acceder a esta plataforma, visita el sitio </span>
                <a href="{url}" rel="noopener noreferrer" target="_blank" style="color: rgb(17, 85, 204);">{url}</a>
                <span style="color: rgb(0, 0, 0);">
                    , al que podrás ingresar con tu ClaveÚnica. <br> Le invitamos a ser parte de los cientos de funcionarios públicos que son informantes y colaboradores de Seguimiento.
                </span></p>
            """)
        },
        {
            "label": "eliminar_usuario",
            "subject": "Sistema de Transformación Digital (PMG-MEI 2025): eliminación de perfil en plataforma",
            "body": dedent("""\
                <p>
                  <span style="background-color: rgb(255, 255, 255); color: rgb(77, 77, 77);">
                    Estimado/a {name}:
                  </span>
                </p>
                <p>
                  <span style="color: rgb(77, 77, 77);">
                    Te informamos que tu {text} ha sido eliminado de la plataforma de reporte del Sistema de Transformación Digital (PMG-MEI 2025),
                    disponible en el sitio 
                  </span>
                  <a href="{url}" rel="noopener noreferrer" target="_blank" style="color: rgb(77, 77, 77);">
                    {url}
                  </a>
                  <span style="color: rgb(77, 77, 77);">.</span>
                </p>
                <p>
                  <span style="color: rgb(77, 77, 77);">
                    Si tienes dudas con esta acción, te recomendamos consultar al Responsable Institucional del Sistema de Transformación Digital en tu institución,
                    o ingresar un ticket en nuestra mesa de servicios.
                  </span>
                </p>
            """)
        }
    ]

    for row in updates:
        conn.execute(
            sa.text("""
                UPDATE automatic_notifications
                SET subject = :subject, body = :body
                WHERE label = :label
            """),
            {
                "subject": row["subject"],
                "body": row["body"],
                "label": row["label"]
            }
        )


def downgrade():
    pass

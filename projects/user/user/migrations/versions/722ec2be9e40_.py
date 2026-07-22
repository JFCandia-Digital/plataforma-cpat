"""empty message

Revision ID: 722ec2be9e40
Revises: aa9cf7cb37d7
Create Date: 2026-02-03 17:45:14.259238

"""
from alembic import op
import sqlalchemy as sa
from textwrap import dedent
from datetime import datetime

# revision identifiers, used by Alembic.
revision = '722ec2be9e40'
down_revision = 'aa9cf7cb37d7'
branch_labels = None
depends_on = None


def upgrade():
    op.execute(""" UPDATE public.automatic_notifications SET label ='cierre_periodo_E1' WHERE label = 'cierre_periodo' """)

    subject = "Sistema de Transformación Digital (PMG-MEI 2025): cierre del proceso"
    
    body_content = dedent("""\
        <p><span style="color: rgb(77, 77, 77);">Estimado/a {name}:</span></p>
        <p><span style="color: rgb(77, 77, 77);">
            Te informamos que la institución {institution} ha finalizado la actualización de información en la plataforma del Sistema de Transformación Digital (PMG-MEI 2025),
            con fecha {date} a las {hours} hrs. Recuerda que con esta acción se informa el avance de tu institución a la Secretaría de Gobierno Digital y no podrás continuar editando la información hasta un nuevo periodo de actualización.
        </span></p>
    """)

    law_id = "20b534d7-e398-4052-a132-c56e657b33f7"
    updated_by = "fdd60a24-a80c-405f-b5ba-ff3450810b9c"
    now = datetime.utcnow()

    query = sa.text("""
        INSERT INTO public.automatic_notifications (label, subject, body, law_id, updated_by, created_at, update_at)
        VALUES (:label, :subject, :body, :law_id, :updated_by, :now, :now)
    """)

    op.execute(query.bindparams(
        label="cierre_periodo_E2",
        subject=subject,
        body=body_content,
        law_id=law_id,
        updated_by=updated_by,
        now=now
    ))

    op.execute(query.bindparams(
        label="cierre_periodo_E3",
        subject=subject,
        body=body_content,
        law_id=law_id,
        updated_by=updated_by,
        now=now
    ))
def downgrade():
    op.execute(""" UPDATE automatic_notifications SET label = 'cierre_periodo' WHERE label = 'cierre_periodo_E1' """)
    op.execute(
        "DELETE FROM public.automatic_notifications "
        "WHERE label IN ('cierre_periodo_E2', 'cierre_periodo_E3') "
        "AND law_id = '20b534d7-e398-4052-a132-c56e657b33f7'"
    )

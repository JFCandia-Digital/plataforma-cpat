"""empty message

Revision ID: 34c0e736f159
Revises: 517866ec247e
Create Date: 2026-05-04 17:13:45.693224

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '34c0e736f159'
down_revision = '517866ec247e'
branch_labels = None
depends_on = None


def upgrade():
    updates = [
        ("Opinión técnica favorable sobre la selección del sitio web institucional principal y el servicio digital más demandado", "OTF_calidadweb")
    ]

    for question_text, template_name in updates:
        op.execute(
            sa.text("UPDATE public.question SET uploap_template = :template WHERE text = :text and type = :type")
            .bindparams(template=template_name, text=question_text, type='File_uploap')
        )

def downgrade():
    pass


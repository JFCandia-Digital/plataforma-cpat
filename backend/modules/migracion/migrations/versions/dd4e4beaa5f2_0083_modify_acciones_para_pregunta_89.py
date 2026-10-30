"""0083 modify acciones para pregunta 89

Revision ID: dd4e4beaa5f2
Revises: 7dec829ef0ba
Create Date: 2023-09-26 15:50:55.772787

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "dd4e4beaa5f2"
down_revision = "7dec829ef0ba"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.alter_column("preguntas", "acciones", type_=sa.String(155), schema="cpat")

    # Update question 89 'acciones'
    op.execute("""
            update cpat.preguntas set acciones = \'{"integracion": {"id_integracion": 1,"path": "/v1/integracion/data/certificados?institucion_code={id_inst_abuelo}" }}\' 
               where id_pregunta = 89
               """)


def downgrade() -> None:
    pass
